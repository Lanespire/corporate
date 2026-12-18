import test from 'node:test';
import assert from 'node:assert/strict';
import worker from '../worker.mjs';

function post(fields, env) {
	const body = new URLSearchParams({
		name: 'Test',
		email: 'test@example.org',
		message: 'test',
		'form-name': 'mvp-contact',
		...fields
	});
	return worker.fetch(
		new Request('https://lanespire.com/', {
			method: 'POST',
			body,
			headers: { 'content-length': String(body.toString().length) }
		}),
		env
	);
}

test('forms only succeed after delivery is accepted', async () => {
	const mail = [];
	const env = {
		EMAIL: { send: async (message) => mail.push(message) },
		FORM_LIMIT: { limit: async () => ({ success: true }) }
	};
	for (const fields of [
		{},
		{ 'form-name': 'contact', subject: 'Test' },
		{ 'form-name': 'launch-lp-contact', purpose: 'Test' }
	]) {
		assert.equal((await post(fields, env)).status, 200);
	}
	assert.equal(mail.length, 3);
	assert.ok(
		mail.every((m) => m.to === 'info@lanespire.com' && m.text.includes('test@example.org'))
	);
	for (const fields of [
		{ 'form-name': 'bad' },
		{ 'bot-field': 'spam' },
		{ email: 'bad' },
		{ 'form-name': 'contact' }
	])
		assert.equal((await post(fields, env)).status, 400);
	assert.equal(mail.length, 3);
	assert.equal((await post({}, {})).status, 503);
	env.EMAIL.send = async () => {
		throw new Error('unavailable');
	};
	assert.equal((await post({}, env)).status, 502);
	env.FORM_LIMIT.limit = async () => ({ success: false });
	assert.equal((await post({}, env)).status, 429);
});

test('LP roots use static content and canonical redirects preserve attribution', async () => {
	for (const lp of ['mvp', 'launch-lp']) {
		const response = await worker.fetch(
			new Request('https://lanespire.com/' + lp + '/test?utm_source=card'),
			{}
		);
		assert.equal(response.status, 301);
		assert.equal(
			response.headers.get('location'),
			'https://' + lp + '.lanespire.com/test?utm_source=card'
		);
		const page = await worker.fetch(new Request('https://' + lp + '.lanespire.com/'), {
			ASSETS: { fetch: (req) => new Response(new URL(req.url).pathname) }
		});
		assert.equal(await page.text(), '/' + lp);
	}
});

test('demo and deck use their own services without forwarding site credentials', async () => {
	const requests = [];
	function service(name) {
		return {
			async fetch(request) {
				requests.push([name, request.url, request.method, await request.text()]);
				assert.equal(request.headers.has('cookie'), false);
				assert.equal(request.headers.has('authorization'), false);
				return new Response('ok');
			}
		};
	}
	const env = { DEMO: service('demo'), DECK: service('deck') };
	await worker.fetch(new Request('https://lanespire.com/showcase?x=1'), env);
	const result = await worker.fetch(
		new Request('https://lanespire.com/d/example/view', {
			method: 'POST',
			body: 'test',
			headers: { cookie: 'test=1', authorization: 'test' }
		}),
		env
	);
	assert.match(result.headers.get('x-robots-tag'), /noindex/);
	assert.equal(result.headers.get('referrer-policy'), 'no-referrer');
	assert.deepEqual(requests, [
		['demo', 'https://matching-api.motoki-takahashi.workers.dev/showcase/?x=1', 'GET', ''],
		['deck', 'https://lanespire-deck.motoki-takahashi.workers.dev/d/example/view', 'POST', 'test']
	]);
});

test('the public site, www redirect and NFC cards work without an origin server', async () => {
	const env = {
		ASSETS: { fetch: async () => new Response('site') },
		EMAIL: {}
	};
	const root = 'https://lanespire.com/';
	const page = await worker.fetch(new Request(root), env);
	assert.equal(await page.text(), 'site');
	assert.equal(page.headers.has('x-robots-tag'), false);
	const www = await worker.fetch(new Request('https://www.lanespire.com/card?ref=nfc'), env);
	assert.equal(www.status, 301);
	assert.equal(www.headers.get('location'), root + 'card?ref=nfc');
	const card = await worker.fetch(new Request(www.headers.get('location')), env);
	assert.equal(card.status, 302);
	assert.equal(card.headers.get('location'), root + '?ref=nfc');
});

test('analytics exposes only a public ingestion key', async () => {
	const request = new Request('https://example.org/analytics-key');
	for (const [key, expected] of [
		['phc_fixture', 'phc_fixture'],
		['private', ''],
		[undefined, '']
	]) {
		const response = await worker.fetch(request, { POSTHOG_PROJECT_KEY: key });
		assert.equal(response.headers.get('cache-control'), 'no-store');
		assert.equal(await response.text(), expected);
	}
});

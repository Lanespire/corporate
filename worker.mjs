const forms = new Map([
	['contact', ['subject', 'message']],
	['mvp-contact', ['message']],
	['launch-lp-contact', ['purpose']]
]);

async function submit(request, env) {
	const error = (status) =>
		new Response('送信できませんでした。info@lanespire.com までご連絡ください。', { status });
	const origin = request.headers.get('origin');
	if (origin && origin !== new URL(request.url).origin) return error(403);
	if (!request.headers.get('content-type')?.startsWith('application/x-www-form-urlencoded'))
		return error(415);
	if (Number(request.headers.get('content-length') ?? Infinity) > 65536) return error(413);
	const data = new URLSearchParams(await request.text());
	const form = data.get('form-name');
	const required = forms.get(form);
	if (
		!required ||
		data.get('bot-field') ||
		['name', 'email', ...required].some((key) => !data.get(key)?.trim()) ||
		!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(data.get('email'))
	)
		return error(400);
	if (!env.EMAIL || !env.FORM_LIMIT) return error(503);
	if (
		!(await env.FORM_LIMIT.limit({ key: request.headers.get('cf-connecting-ip') || 'unknown' }))
			.success
	)
		return error(429);
	try {
		await env.EMAIL.send({
			from: 'website@notify.lanespire.com',
			to: 'info@lanespire.com',
			subject: 'お問い合わせ ' + form,
			text: Array.from(data, ([key, value]) => key + '：' + value).join('\n')
		});
	} catch {
		return error(502);
	}
	return new Response('お問い合わせを受け付けました。ありがとうございます。');
}

export default {
	async fetch(request, env) {
		const url = new URL(request.url);
		const path = url.pathname;
		if (url.hostname === 'www.lanespire.com') {
			url.hostname = 'lanespire.com';
			return Response.redirect(url, 301);
		}
		if (path === '/analytics-key' && request.method === 'GET') {
			const key = env.POSTHOG_PROJECT_KEY || '';
			return new Response(/^phc_[a-zA-Z0-9_-]+$/.test(key) ? key : '', {
				headers: { 'Cache-Control': 'no-store' }
			});
		}
		if (path === '/' && request.method === 'POST') return submit(request, env);
		if (path === '/card') return Response.redirect(new URL('/' + url.search, url), 302);
		const lp = path.match(/^\/(mvp|launch-lp)(?:\.html)?(?:\/(.*))?$/);
		if (lp)
			return Response.redirect(
				'https://' + lp[1] + '.lanespire.com/' + (lp[2] || '') + url.search,
				301
			);
		const deck = path.startsWith('/d/');
		const demo = path === '/showcase' || path.startsWith('/showcase/');
		let response;
		if (deck || demo) {
			url.protocol = 'https:';
			url.host = deck
				? 'lanespire-deck.motoki-takahashi.workers.dev'
				: 'matching-api.motoki-takahashi.workers.dev';
			url.port = '';
			if (path === '/showcase') url.pathname += '/';
			const upstream = new Request(url, request);
			for (const header of ['cookie', 'authorization', 'host']) upstream.headers.delete(header);
			const service = deck ? env.DECK : env.DEMO;
			response = await service.fetch(upstream, { redirect: 'manual' });
		} else {
			if (path === '/' && ['mvp.lanespire.com', 'launch-lp.lanespire.com'].includes(url.hostname))
				url.pathname = '/' + url.hostname.split('.')[0];
			const preview = url.searchParams.get('preview');
			if (!env.EMAIL && path === '/' && ['mvp', 'launch-lp'].includes(preview))
				url.pathname = '/' + preview;
			if (url.hostname === 'mvp.lanespire.com' && path.startsWith('/assets/'))
				url.pathname = '/mvp' + path;
			response = await env.ASSETS.fetch(new Request(url, request));
		}
		const result = new Response(response.body, response);
		if (!env.EMAIL) result.headers.set('X-Robots-Tag', 'noindex');
		if (deck) {
			result.headers.set('X-Robots-Tag', 'noindex, nofollow, noarchive, nosnippet, noimageindex');
			result.headers.set('Referrer-Policy', 'no-referrer');
		} else if (result.ok) {
			if (path.startsWith('/ogp/')) result.headers.set('Cache-Control', 'public, max-age=86400');
			else if (
				path.startsWith('/_app/immutable/') ||
				path.startsWith('/showcase/_expo/') ||
				/\.(avif|webp)$/.test(path)
			)
				result.headers.set('Cache-Control', 'public, max-age=31536000, immutable');
			else if (demo) result.headers.set('Cache-Control', 'public, max-age=0, must-revalidate');
		}
		return result;
	}
};

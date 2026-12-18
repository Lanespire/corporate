// GA4 for lanespire.com and its LP subdomains; never sends form field values.
(() => {
	const host = location.hostname;
	if (host !== 'lanespire.com' && !host.endsWith('.lanespire.com')) return;
	const business = new Map([
		['lanespire.com', 'corporate'],
		['mvp.lanespire.com', 'mvp'],
		['launch-lp.lanespire.com', 'launch-lp']
	]).get(host);
	const key =
		business && location.protocol === 'https:' && !location.pathname.startsWith('/d/')
			? fetch('/analytics-key', { referrerPolicy: 'no-referrer' })
					.then((r) => (r.ok ? r.text() : ''))
					.catch(() => '')
			: null;
	const visitor = key && crypto.randomUUID();
	let errors = 0;
	function capture(event, type) {
		if (!key || location.pathname.startsWith('/d/')) return;
		const properties = {
			business,
			$host: host,
			$pathname: location.pathname === '/guides/mvp-development-cost' ? location.pathname : '/',
			$process_person_profile: false,
			$geoip_disable: true
		};
		if (type) {
			if (++errors > 5) return;
			properties.$exception_list = [{ type, value: business + ' ' + type }];
		}
		key
			.then((api_key) => {
				if (!/^phc_[a-zA-Z0-9_-]+$/.test(api_key)) return;
				return fetch('https://us.i.posthog.com/i/v0/e/', {
					method: 'POST',
					credentials: 'omit',
					keepalive: true,
					referrerPolicy: 'no-referrer',
					body: JSON.stringify({ api_key, event, distinct_id: visitor, properties })
				});
			})
			.catch(() => {});
	}
	capture('$pageview');
	window.addEventListener('lanespire:pageview', () => capture('$pageview'));
	window.addEventListener('error', () => capture('$exception', 'BrowserError'));
	window.addEventListener('unhandledrejection', () => capture('$exception', 'UnhandledRejection'));
	const id = 'G-JZMQNH9G57';
	window.dataLayer = window.dataLayer || [];
	window.gtag = function () {
		window.dataLayer.push(arguments);
	};
	window.gtag('js', new Date());
	window.gtag('config', id);
	const script = document.createElement('script');
	script.async = true;
	script.src = `https://www.googletagmanager.com/gtag/js?id=${id}`;
	document.head.appendChild(script);
	const sinceLoad = () => {
		const seconds = performance.now() / 1000;
		if (seconds < 30) return 'under_30s';
		if (seconds < 60) return '30_59s';
		return seconds < 180 ? '60_179s' : '180s_plus';
	};
	// The Worker rejects a submission whose honeypot is filled, so it is not counted as a lead.
	const lead = (form, trap) => {
		if (!trap) capture('generate_lead');
		window.gtag('event', trap ? 'lead_honeypot' : 'generate_lead', {
			form_name: form,
			lead_time: sinceLoad(),
			transport_type: 'beacon'
		});
	};
	window.addEventListener('lanespire:lead', (event) =>
		lead(String(event.detail?.form || ''), event.detail?.trap === true)
	);
	document.addEventListener('click', (event) => {
		const link = event.target instanceof Element ? event.target.closest('a[data-cta]') : null;
		if (link) capture('cta_click');
		if (link)
			window.gtag('event', 'cta_click', { cta_name: link.dataset.cta, transport_type: 'beacon' });
	});
	document.addEventListener('submit', (event) => {
		const form = event.target;
		if (form instanceof HTMLFormElement && form.dataset.leadOnSubmit && !event.defaultPrevented)
			lead(form.dataset.leadOnSubmit, Boolean(form.elements.namedItem('bot-field')?.value));
	});
})();

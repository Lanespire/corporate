// GA4 for lanespire.com and its LP subdomains; never sends form field values.
(() => {
	const host = location.hostname;
	if (host !== 'lanespire.com' && !host.endsWith('.lanespire.com')) return;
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
	const lead = (form, trap) =>
		window.gtag('event', trap ? 'lead_honeypot' : 'generate_lead', {
			form_name: form,
			lead_time: sinceLoad(),
			transport_type: 'beacon'
		});
	window.addEventListener('lanespire:lead', (event) =>
		lead(String(event.detail?.form || ''), event.detail?.trap === true)
	);
	document.addEventListener('click', (event) => {
		const link = event.target instanceof Element ? event.target.closest('a[data-cta]') : null;
		if (link)
			window.gtag('event', 'cta_click', { cta_name: link.dataset.cta, transport_type: 'beacon' });
	});
	document.addEventListener('submit', (event) => {
		const form = event.target;
		if (form instanceof HTMLFormElement && form.dataset.leadOnSubmit && !event.defaultPrevented)
			lead(form.dataset.leadOnSubmit, Boolean(form.elements.namedItem('bot-field')?.value));
	});
})();

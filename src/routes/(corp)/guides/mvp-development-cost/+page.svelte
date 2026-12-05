<script lang="ts">
	import { jsonLd, site } from '$lib/corp/content';
	import copy from '$lib/corp/guides/mvp-cost-copy.json';
	import facts from '$lib/corp/guides/mvp-cost-facts.json';

	// Prices and scope come from the service page (facts file); wording comes from the reviewed manuscript.
	const heading = 'MVP開発の費用と期間';
	const url = 'https://lanespire.com/guides/mvp-development-cost';
	const service = 'https://mvp.lanespire.com/';
	const consult = `${service}#cta`;
	const range = (value: string) => value.replace('2-4週間', '2〜4週間');
	// Every price is before tax and the 7 days count from the kickoff (owner, 2026-12-02, D-173).
	// The service page marks only Lite and still says 契約時 until it follows.
	const tax = facts.confirmed.tax;
	const plans = facts.plans.map((plan) => ({ ...plan, price: plan.price.replace(tax, '') }));
	const dateJa = (value: string) => {
		const [y, m, d] = value.split('-').map(Number);
		return `${y}年${m}月${d}日`;
	};
	const KEEP =
		/(MVP検証 Lite|Google Meet|最短\d+日|¥[\d,]+〜?(?:¥[\d,]+)?(?:（税抜）)?(?:\/[月件])?|\d+(?:[〜-]\d+)?(?:万円〜?(?:（税抜）)?|日|週間|画面|分|件|つ))/g;
	const parts = (value: string) =>
		value
			.split(KEEP)
			.map((text, i) => ({ text, keep: i % 2 === 1 }))
			.filter((part) => part.text);
	const org = { '@type': 'Organization', name: site.name, url: site.url };
	const data = {
		'@context': 'https://schema.org',
		'@graph': [
			{
				'@type': 'Article',
				headline: heading,
				description: copy.description,
				url,
				mainEntityOfPage: url,
				inLanguage: 'ja',
				datePublished: facts.published,
				dateModified: facts.updated,
				author: org,
				publisher: org
			},
			{
				'@type': 'BreadcrumbList',
				itemListElement: [
					{ '@type': 'ListItem', position: 1, name: 'ホーム', item: site.url },
					{ '@type': 'ListItem', position: 2, name: heading, item: url }
				]
			},
			{
				'@type': 'FAQPage',
				mainEntity: copy.faq.map((item) => ({
					'@type': 'Question',
					name: item.q,
					acceptedAnswer: { '@type': 'Answer', text: item.a }
				}))
			}
		]
	};
</script>

<svelte:head>
	<title>{copy.title}</title>
	<meta name="description" content={copy.description} />
	<link rel="canonical" href={url} />
	<meta property="og:type" content="article" />
	<meta property="og:locale" content="ja_JP" />
	<meta property="og:title" content={copy.title} />
	<meta property="og:description" content={copy.description} />
	<meta property="og:url" content={url} />
	<meta property="og:image" content={site.ogImage} />
	<meta name="twitter:card" content="summary_large_image" />
	<!-- eslint-disable-next-line svelte/no-at-html-tags -- JSON-LD is built only from static local content. -->
	{@html jsonLd(data)}
</svelte:head>

{#snippet rich(value: string)}{#each parts(value) as part, i (i)}{#if part.keep}<span class="nw"
				>{part.text}</span
			>{:else}{part.text}{/if}{/each}{/snippet}

<!-- eslint-disable svelte/no-navigation-without-resolve -- Served from the domain root; links are fixed paths. -->
<main id="main" class="guide">
	<article class="wrap">
		<nav class="crumbs" aria-label="パンくず">
			<a href="/">ホーム</a>
			<span aria-hidden="true">›</span>
			<span aria-current="page">{heading}</span>
		</nav>
		<h1>{heading}</h1>
		<p class="date">更新日：<time datetime={facts.updated}>{dateJa(facts.updated)}</time></p>
		{#each copy.answer as text (text)}
			<p class="answer">{@render rich(text)}</p>
		{/each}

		<div class="box summary">
			<p class="box-title">要点</p>
			<ul>
				{#each copy.summary as line (line)}
					<li>{@render rich(line)}</li>
				{/each}
			</ul>
		</div>
		<p class="go">
			<a class="btn btn-primary" href={consult} data-cta="guide-mvp-cost-top">{copy.button}</a>
		</p>

		<figure class="flow" aria-label="開発開始から公開版までの流れ">
			<ol>
				{#each facts.milestones as step, i (step.when)}
					<li class="step step-{i + 1}">
						<span class="when">{range(step.when)}</span>
						<strong>{step.stage}</strong>
						<span class="what">{step.what}</span>
					</li>
				{/each}
			</ol>
		</figure>

		<nav class="box toc" aria-label="目次">
			<p class="box-title">目次</p>
			<ol>
				{#each copy.sections as section (section.id)}
					<li><a href="#{section.id}">{section.heading}</a></li>
				{/each}
				<li><a href="#faq">よくある質問</a></li>
			</ol>
		</nav>

		{#each copy.sections as section (section.id)}
			<section id={section.id} aria-labelledby="{section.id}-title">
				<h2 id="{section.id}-title">{@render rich(section.heading)}</h2>
				<p class="conclusion"><strong>{@render rich(section.lead)}</strong></p>
				{#each section.body as text (text)}
					<p>{@render rich(text)}</p>
				{/each}
				{#if section.id === 's1'}
					<table class="plans">
						<thead>
							<tr
								><th scope="col">プラン</th><th scope="col">料金</th><th scope="col"
									>向いている段階</th
								></tr
							>
						</thead>
						<tbody>
							{#each plans as plan, i (plan.name)}
								<tr>
									<th scope="row">{plan.name}</th>
									<td class="price"
										><span class="nw">{plan.price}</span><span class="nw">{tax}</span></td
									>
									<td data-label="向いている段階">{copy.fit[i]}</td>
								</tr>
							{/each}
						</tbody>
					</table>
				{:else if section.id === 's2'}
					<table class="days">
						<thead>
							<tr><th scope="col">日</th><th scope="col">すること</th></tr>
						</thead>
						<tbody>
							{#each facts.days as day (day.day)}
								<tr>
									<th scope="row"><span class="nw">{day.day}</span></th>
									<td><b>{day.task}</b><span class="note">{day.note}</span></td>
								</tr>
							{/each}
						</tbody>
					</table>
				{:else if section.id === 's3'}
					<table class="included">
						<thead>
							<tr><th scope="col">含まれるもの</th><th scope="col">中身</th></tr>
						</thead>
						<tbody>
							{#each facts.included as row (row.item)}
								<tr><th scope="row">{row.item}</th><td>{row.note}</td></tr>
							{/each}
						</tbody>
					</table>
				{:else if section.id === 's4'}
					<table class="addons">
						<thead>
							<tr
								><th scope="col">足したいこと</th><th scope="col">料金{tax}</th></tr
							>
						</thead>
						<tbody>
							{#each facts.addons as row (row.item)}
								<tr>
									<th scope="row">{row.item}<span class="note">{row.note}</span></th>
									<td class="price"><span class="nw">{row.price}</span></td>
								</tr>
							{/each}
						</tbody>
					</table>
				{:else}
					<ul class="points">
						{#each copy.points as point (point)}
							<li>{@render rich(point)}</li>
						{/each}
					</ul>
				{/if}
			</section>
		{/each}

		<section id="faq" aria-labelledby="faq-title">
			<h2 id="faq-title">よくある質問</h2>
			{#each copy.faq as item (item.q)}
				<div class="qa">
					<h3>{item.q}</h3>
					<p>{@render rich(item.a)}</p>
				</div>
			{/each}
		</section>

		<div class="box end">
			{#each copy.closing as text (text)}
				<p>{@render rich(text)}</p>
			{/each}
			<p class="go">
				<a class="btn btn-primary" href={consult} data-cta="guide-mvp-cost-end">{copy.button}</a>
			</p>
			<p class="more"><a href={service}>MVP検証パッケージの詳細を見る</a></p>
		</div>
	</article>
</main>

<style>
	.guide {
		padding: calc(var(--header-h) + clamp(24px, 5vw, 56px)) var(--pad) clamp(72px, 10vw, 128px);
		color: var(--ink);
	}
	.wrap {
		max-width: 720px;
		margin-inline: auto;
		line-height: 1.9;
		word-break: auto-phrase;
		overflow-wrap: anywhere;
	}
	.nw {
		white-space: nowrap;
	}
	.crumbs {
		display: flex;
		flex-wrap: wrap;
		gap: 8px;
		font-size: 13px;
		color: var(--muted);
	}
	.crumbs a,
	.toc a,
	.more a {
		color: var(--blue-ink);
		text-decoration: underline;
		text-underline-offset: 3px;
	}
	h1 {
		margin-top: 20px;
		font-size: clamp(28px, 4.6vw, 44px);
		font-weight: 800;
		line-height: 1.35;
		letter-spacing: 0.02em;
	}
	.date {
		margin-top: 12px;
		font-size: 13px;
		color: var(--muted);
	}
	.answer {
		margin-top: 24px;
		font-size: clamp(17px, 1.5vw, 19px);
		font-weight: 700;
	}
	section p,
	.end p {
		margin-top: 1.2em;
		color: var(--text);
	}
	.box {
		margin-top: 28px;
		padding: 20px 22px;
		border: 1px solid var(--line);
		border-radius: var(--r-md);
		background: #fff;
	}
	.summary {
		border-color: #c9d8f6;
		background: var(--blue-soft);
	}
	.box-title {
		font-size: 14px;
		font-weight: 800;
		letter-spacing: 0.08em;
		color: var(--blue-ink);
	}
	.summary li,
	.points li {
		position: relative;
		margin-top: 8px;
		padding-left: 22px;
		font-weight: 700;
	}
	.summary li::before,
	.points li::before {
		content: '';
		position: absolute;
		left: 2px;
		top: 0.72em;
		width: 10px;
		height: 10px;
		border-radius: 50%;
		background: var(--blue);
	}
	.go {
		margin-top: 28px;
	}
	.flow {
		margin-top: 36px;
	}
	.flow ol {
		display: grid;
		grid-template-columns: repeat(3, minmax(0, 1fr));
		gap: 28px;
	}
	.step {
		position: relative;
		display: grid;
		gap: 4px;
		padding: 18px 16px;
		border-radius: var(--r-md);
		line-height: 1.5;
	}
	.step:not(:last-child)::after {
		content: '→';
		position: absolute;
		right: -24px;
		top: 50%;
		translate: 0 -50%;
		font-weight: 800;
		color: var(--muted);
	}
	.step .when {
		font-size: clamp(20px, 2.4vw, 24px);
		font-weight: 800;
		white-space: nowrap;
	}
	.step strong {
		font-size: 16px;
	}
	.step .what {
		font-size: 14px;
	}
	.step-1 {
		background: var(--pale-2);
	}
	.step-2 {
		background: var(--navy);
		color: #fff;
	}
	.step-3 {
		background: #e3f4ec;
		color: #0d4f3a;
	}
	.toc ol {
		margin-top: 6px;
		counter-reset: toc;
	}
	.toc li {
		counter-increment: toc;
		margin-top: 6px;
		padding-left: 28px;
		text-indent: -28px;
	}
	.toc li::before {
		content: counter(toc) '.';
		display: inline-block;
		width: 28px;
		text-indent: 0;
		font-weight: 800;
		color: var(--blue-ink);
	}
	section {
		scroll-margin-top: calc(var(--header-h) + 16px);
	}
	h2 {
		margin-top: 64px;
		padding: 2px 0 2px 16px;
		border-left: 6px solid var(--blue);
		font-size: clamp(21px, 2.6vw, 27px);
		font-weight: 800;
		line-height: 1.5;
	}
	.conclusion {
		font-size: clamp(17px, 1.5vw, 18px);
	}
	.conclusion strong {
		color: var(--ink);
	}
	table {
		width: 100%;
		margin-top: 24px;
		border-collapse: collapse;
		font-size: 16px;
		line-height: 1.7;
	}
	th,
	td {
		padding: 12px 14px;
		border-bottom: 1px solid var(--line);
		text-align: left;
		vertical-align: top;
	}
	thead th {
		background: var(--navy);
		color: #fff;
		font-size: 14px;
		font-weight: 700;
	}
	tbody th {
		font-weight: 700;
		color: var(--ink);
	}
	td {
		color: var(--text);
	}
	.price {
		font-weight: 800;
		color: var(--ink);
	}
	.plans tbody th,
	.plans .price {
		white-space: nowrap;
	}
	.plans td:last-child {
		text-wrap: balance;
	}
	.addons .price {
		text-align: right;
	}
	.addons thead th:last-child {
		text-align: right;
	}
	.days tbody th {
		color: var(--blue-ink);
	}
	.included tbody th {
		width: 9.5em;
	}
	.note {
		display: block;
		font-size: 14px;
		font-weight: 400;
		color: var(--muted);
	}
	.points {
		margin-top: 20px;
	}
	.qa {
		margin-top: 28px;
		padding-top: 24px;
		border-top: 1px solid var(--line);
	}
	.qa h3 {
		font-size: 18px;
		font-weight: 800;
		line-height: 1.6;
	}
	.qa p {
		margin-top: 8px;
	}
	.end {
		margin-top: 64px;
		padding: 28px 24px;
		border-color: #c9d8f6;
		background: var(--pale);
		text-align: center;
	}
	.end p:first-child {
		margin-top: 0;
		font-weight: 700;
		color: var(--ink);
	}
	.more {
		font-size: 15px;
	}
	@media (max-width: 640px) {
		.flow ol {
			grid-template-columns: 1fr;
			gap: 30px;
		}
		.step:not(:last-child)::after {
			content: '↓';
			right: auto;
			left: 50%;
			top: auto;
			bottom: -30px;
			translate: -50% 0;
		}
		.plans thead {
			position: absolute;
			width: 1px;
			height: 1px;
			overflow: hidden;
			clip-path: inset(50%);
		}
		.plans,
		.plans tbody,
		.plans tr,
		.plans th,
		.plans td {
			display: block;
		}
		.plans tr {
			margin-top: 12px;
			padding: 14px 16px;
			border: 1px solid var(--line);
			border-radius: var(--r-sm);
		}
		.plans th,
		.plans td {
			padding: 0;
			border: 0;
		}
		.plans .price {
			white-space: normal;
		}
		.plans td[data-label]::before {
			content: attr(data-label) '：';
			font-size: 14px;
			font-weight: 400;
			color: var(--muted);
		}
		th,
		td {
			padding: 12px 10px;
		}
		.included tbody th {
			width: 7.5em;
		}
		.end .btn,
		.go .btn {
			width: 100%;
		}
	}
</style>

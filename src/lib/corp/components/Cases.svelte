<script lang="ts">
	import { onMount } from 'svelte';
	import { cases, casesSection } from '$lib/corp/content';
	import { clamp, parallax, reducedMotion, reveal, whileVisible } from '$lib/corp/motion';
	import CaseArt from './CaseArt.svelte';
	import SectionHead from './SectionHead.svelte';

	const featured = cases.filter((item) => item.featured);
	const others = cases.filter((item) => !item.featured);

	let stack: HTMLElement | undefined = $state();
	let stacked = $state(false);

	onMount(() => {
		if (reducedMotion() || !stack) return;
		const query = matchMedia('(min-width: 1024px) and (min-height: 700px)');
		const cards = Array.from(stack.querySelectorAll<HTMLElement>('.case'));
		const measure = () => {
			const room = innerHeight - 72 - 20 - cards.length * 14 - 24;
			stacked =
				query.matches &&
				cards.every((card) => (card.firstElementChild as HTMLElement).offsetHeight <= room);
		};
		let measured = false;
		const remeasure = () => {
			if (measured) measure();
		};
		addEventListener('resize', remeasure, { passive: true });
		const tilt = (event: PointerEvent) => {
			const card = (event.target as HTMLElement).closest<HTMLElement>('.case');
			if (!card || event.pointerType !== 'mouse') return;
			const rect = card.getBoundingClientRect();
			card.style.setProperty('--tx', ((event.clientX - rect.left) / rect.width - 0.5).toFixed(3));
			card.style.setProperty('--ty', ((event.clientY - rect.top) / rect.height - 0.5).toFixed(3));
		};
		const rest = (event: PointerEvent) => {
			const card = (event.target as HTMLElement).closest<HTMLElement>('.case');
			card?.style.setProperty('--tx', '0');
			card?.style.setProperty('--ty', '0');
		};
		const list = stack;
		list.addEventListener('pointermove', tilt, { passive: true });
		list.addEventListener('pointerout', rest, { passive: true });
		const stop = whileVisible(list, () => {
			if (!measured) {
				measured = true;
				measure();
			}
			if (!stacked) return;
			for (let i = 0; i < cards.length - 1; i++) {
				const current = cards[i].getBoundingClientRect();
				const next = cards[i + 1].getBoundingClientRect();
				if (current.bottom < -200 || current.top > innerHeight + 200) continue;
				const cover = clamp(1 - (next.top - current.top) / current.height);
				cards[i].style.setProperty('--cover', cover.toFixed(3));
			}
		});
		return () => {
			stop();
			removeEventListener('resize', remeasure);
			list.removeEventListener('pointermove', tilt);
			list.removeEventListener('pointerout', rest);
		};
	});
</script>

<section class="section cases cv" id="cases" aria-labelledby="cases-title">
	<span id="works" class="anchor"></span>
	<span id="products" class="anchor"></span>
	<div class="container">
		<div class="top">
			<SectionHead
				id="cases-title"
				eyebrow={casesSection.eyebrow}
				lines={casesSection.lines}
				lead={casesSection.lead}
			/>
			<div class="top-art" use:parallax={36} data-reveal use:reveal>
				<img
					src="/corporate/sections/03-cases.webp"
					width="1600"
					height="1067"
					alt=""
					loading="lazy"
					decoding="async"
				/>
			</div>
		</div>

		<ol class="stack" class:stacked bind:this={stack}>
			{#each featured as item, i (item.slug)}
				<li class="case" style="--i:{i}">
					<article class="case-in">
						<div class="visual">
							<CaseArt slug={item.slug} />
						</div>
						<div class="body">
							<p class="kicker">
								<span class="no">CASE {String(i + 1).padStart(2, '0')}</span>
								{#if item.industry}<span class="tag plain">{item.industry}</span>{/if}
							</p>
							<h3>{item.title}</h3>
							{#if item.summary}
								<p class="about">
									<span class="summary">{item.summary}</span>{#if item.point}<span class="point"
											>{item.point}</span
										>{/if}
								</p>
							{/if}
							<ul class="tech">
								{#each item.tech.slice(0, 5) as tech (tech)}
									<li class="chip">{tech}</li>
								{/each}
								{#if item.tech.length > 5}
									<li class="chip more">+{item.tech.length - 5}</li>
								{/if}
							</ul>
						</div>
					</article>
				</li>
			{/each}
		</ol>

		<div class="others">
			{#if others.length}
				<h3 class="others-title" data-reveal use:reveal>{casesSection.more}</h3>
				<ul>
					{#each others as item, i (item.slug)}
						<li class="row" data-reveal use:reveal style="--d:{i * 90}ms">
							<img
								class="row-thumb"
								src="/corporate/cases/{item.slug}-800.webp"
								width="800"
								height="600"
								alt=""
								loading="lazy"
								decoding="async"
							/>
							<div class="row-main">
								{#if item.industry}<p class="row-kicker">
										<span class="tag plain">{item.industry}</span>
									</p>{/if}
								<p class="row-title">{item.title}</p>
								{#if item.summary}<p class="row-sub">{item.summary}</p>{/if}
								<ul class="tech row-tech">
									{#each item.tech.slice(0, 3) as tech (tech)}
										<li class="chip">{tech}</li>
									{/each}
									{#if item.tech.length > 3}
										<li class="chip more">+{item.tech.length - 3}</li>
									{/if}
								</ul>
							</div>
						</li>
					{/each}
				</ul>
			{/if}
			<p class="note" data-reveal use:reveal>{casesSection.note}</p>
			<p class="next" data-reveal use:reveal>
				<span
					>{#each casesSection.next.text.split(/(?=ご相談)/) as phrase}<span class="ph"
							>{phrase}</span
						>{/each}</span
				>
				<!-- eslint-disable-next-line svelte/no-navigation-without-resolve -- Fixed root contact anchor. -->
				<a href={casesSection.next.href} data-cta={casesSection.next.cta}>
					{casesSection.next.label}
					<svg class="arr" viewBox="0 0 24 24" aria-hidden="true"
						><path d="M4 12h15M13 6l6 6-6 6" /></svg
					>
				</a>
			</p>
		</div>
	</div>
</section>

<style>
	.cases {
		padding-bottom: clamp(56px, 7vw, 96px);
	}
	.anchor {
		position: absolute;
		top: 0;
	}
	.top {
		display: grid;
		grid-template-columns: minmax(0, 1fr) minmax(0, 0.8fr);
		gap: clamp(24px, 5vw, 80px);
		align-items: end;
	}
	.top-art {
		overflow: hidden;
		border-radius: var(--r-lg);
		aspect-ratio: 16 / 9;
		background: var(--pale);
	}
	.top-art img {
		width: 100%;
		height: 118%;
		object-fit: cover;
		transform: translate3d(0, calc(-7% + var(--py, 0px)), 0);
	}
	.stack {
		margin-top: clamp(48px, 6vw, 88px);
		display: grid;
		gap: 28px;
	}
	.case-in {
		position: relative;
		display: grid;
		grid-template-columns: minmax(0, 0.82fr) minmax(0, 1fr);
		gap: clamp(20px, 3vw, 48px);
		padding: clamp(16px, 2vw, 28px);
		border: 1px solid var(--line);
		border-radius: var(--r-lg);
		background: #fff;
		box-shadow: 0 30px 60px -44px rgba(17, 41, 64, 0.45);
		transition:
			border-color 0.5s var(--ease-out),
			box-shadow 0.5s var(--ease-out);
	}
	.case-in::after {
		content: '';
		position: absolute;
		inset: 0;
		border-radius: inherit;
		background: var(--navy);
		opacity: calc(var(--cover, 0) * 0.28);
		pointer-events: none;
	}
	.case:hover .case-in,
	.case:focus-within .case-in {
		border-color: rgba(50, 107, 227, 0.55);
		box-shadow: 0 40px 70px -40px rgba(34, 84, 196, 0.55);
	}
	.visual {
		min-height: 260px;
		transform: perspective(1000px) rotateY(calc(var(--tx, 0) * 5deg))
			rotateX(calc(var(--ty, 0) * -4deg));
		transition: transform 0.6s var(--ease-out);
	}
	.body {
		display: flex;
		flex-direction: column;
		justify-content: center;
		padding: clamp(4px, 1vw, 16px) clamp(0px, 1vw, 12px) 4px 0;
	}
	.kicker {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 10px 12px;
	}
	.no {
		font-size: 13px;
		font-weight: 800;
		letter-spacing: 0.16em;
		color: var(--blue);
	}
	.tag.plain {
		background: var(--pale);
		color: var(--navy-2);
	}
	h3 {
		margin-top: 14px;
		font-family: var(--font-sans);
		word-break: auto-phrase;
		overflow-wrap: anywhere;
		font-size: clamp(22px, 2.3vw, 32px);
		font-weight: 800;
		line-height: 1.45;
		color: var(--ink);
	}
	.about {
		margin-top: 14px;
		font-size: 16px;
		line-height: 1.85;
		color: var(--ink);
	}
	.tech {
		display: flex;
		flex-wrap: wrap;
		gap: 6px;
		margin-top: 22px;
		padding-top: 20px;
		border-top: 1px solid var(--line);
	}
	.chip.more {
		background: var(--pale);
		border-color: transparent;
		color: var(--muted);
	}

	/* Desktop: each card sticks and the next one slides over it. */
	.stack.stacked {
		gap: 0;
	}
	.stacked .case {
		position: sticky;
		top: calc(var(--header-h) + 20px + var(--i) * 14px);
		padding-bottom: 40px;
	}
	.stacked .case-in {
		transform: scale(calc(1 - var(--cover, 0) * 0.045));
		transform-origin: 50% 0;
		will-change: transform;
	}

	.others {
		margin-top: clamp(40px, 5vw, 72px);
	}
	.others-title {
		margin: 0;
		font-size: 15px;
		letter-spacing: 0.12em;
		color: var(--muted);
		font-family: var(--font-sans);
	}
	.others > ul {
		margin-top: 14px;
		border-top: 1px solid var(--line);
	}
	.row {
		display: grid;
		grid-template-columns: auto minmax(0, 1fr);
		align-items: start;
		gap: clamp(14px, 2.4vw, 32px);
		padding: 20px clamp(4px, 1.2vw, 20px);
		border-bottom: 1px solid var(--line);
	}
	.row-thumb {
		width: 104px;
		height: 78px;
		border-radius: 12px;
		object-fit: cover;
		background: var(--pale);
	}
	.row-main {
		display: grid;
		gap: 2px;
		min-width: 0;
	}
	.row-kicker {
		margin-bottom: 4px;
	}
	.row-tech {
		gap: 5px;
		margin-top: 10px;
		padding-top: 0;
		border-top: 0;
	}
	.row-tech .chip {
		min-height: 26px;
		padding: 1px 9px;
		font-size: 12px;
		white-space: normal;
	}
	.row-title {
		font-size: clamp(17px, 1.7vw, 22px);
		font-weight: 800;
		line-height: 1.5;
		color: var(--ink);
	}
	.row-sub {
		font-size: 14px;
		line-height: 1.7;
		color: var(--muted);
	}
	.note {
		margin-top: 16px;
		font-size: 13px;
		color: var(--muted);
	}

	.next {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 4px 20px;
		margin-top: 28px;
		padding-top: 24px;
		border-top: 1px solid var(--line);
		font-size: 16px;
		line-height: 1.8;
		color: var(--ink);
	}
	.ph {
		display: inline-block;
	}
	.next a {
		display: inline-flex;
		align-items: center;
		gap: 8px;
		flex: none;
		white-space: nowrap;
		min-height: 44px;
		font-weight: 800;
		color: var(--blue);
		text-decoration: underline;
		text-underline-offset: 4px;
	}

	@media (max-width: 900px) {
		.top {
			grid-template-columns: minmax(0, 1fr);
		}
		.top-art {
			display: none;
		}
		.case-in {
			grid-template-columns: minmax(0, 1fr);
		}
		.visual {
			min-height: 0;
			aspect-ratio: 16 / 11;
		}
		.body {
			padding: 0 4px 6px;
		}
		.row {
			grid-template-columns: auto minmax(0, 1fr);
		}
		.row-thumb {
			width: 72px;
			height: 54px;
		}
	}
</style>

<script lang="ts">
	import ExternalLink from 'lucide-svelte/icons/external-link';
	import { caseExamples, caseNote, ownedExamples } from '$lib/lp/examples';
</script>

<!-- Owner, 2026-12-03 (D-191): the company site's own services and cases, word for word. No customer voices, and nothing here backs the reasons section. -->
<section id="examples" class="mvp-section examples" aria-label="自社サービスと開発事例">
	<div class="mvp-container">
		<header class="head">
			<h2 class="mvp-heading-2">自社サービス</h2>
		</header>

		<ul class="grid owned">
			{#each ownedExamples as example (example.id)}
				<li>
					<a
						class="owned-card"
						href={example.url}
						target="_blank"
						rel="noopener external"
						data-cta="mvp-example-{example.id}"
					>
						<span class="shot">
							<enhanced:img
								src={example.image}
								alt="{example.name}の公開サイトの画面"
								loading="lazy"
							/>
						</span>
						<span class="owned-text">
							<span class="tag">{example.tag}</span>
							<strong class="name">{example.name}</strong>
							<span class="desc">{example.description}</span>
							<span class="link">
								公開サイト
								<ExternalLink size={14} strokeWidth={2.2} aria-hidden="true" />
							</span>
						</span>
					</a>
				</li>
			{/each}
		</ul>

		<header class="head head--second">
			<h2 class="mvp-heading-2">開発事例</h2>
			<p class="note">{caseNote}</p>
		</header>

		<ul class="grid cases">
			{#each caseExamples as item (item.slug)}
				<li class="case-card">
					{#if item.industry}
						<span class="tag">{item.industry}</span>
					{/if}
					<h3 class="case-title">{item.title}</h3>
					<p class="case-summary">{item.summary}</p>
				</li>
			{/each}
		</ul>
	</div>
</section>

<style>
	.examples {
		background: var(--mvp-bg);
		border-top: 1px solid var(--mvp-border);
		/* A direct link to this section stops below the sticky header. */
		scroll-margin-top: 80px;
	}

	.head {
		text-align: center;
		max-width: 720px;
		margin: 0 auto var(--mvp-space-10);
	}

	.head--second {
		margin-top: var(--mvp-space-16);
	}

	.note {
		margin-top: var(--mvp-space-3);
		font-size: var(--mvp-fs-body-sm);
		color: var(--mvp-text-muted);
		line-height: var(--mvp-lh-normal);
	}

	.grid {
		display: grid;
		grid-template-columns: repeat(4, minmax(0, 1fr));
		gap: var(--mvp-space-6);
	}

	.grid > li {
		min-width: 0;
	}

	.owned-card,
	.case-card {
		background: var(--mvp-surface);
		border: 1px solid var(--mvp-border);
		border-radius: var(--mvp-radius-card);
	}

	.owned-card {
		display: flex;
		flex-direction: column;
		height: 100%;
		overflow: hidden;
		box-shadow: var(--mvp-shadow-card);
		color: var(--mvp-text);
		transition:
			box-shadow var(--mvp-transition),
			transform var(--mvp-transition),
			border-color var(--mvp-transition);
	}

	.owned-card:hover {
		box-shadow: var(--mvp-shadow-card-hover);
		transform: translateY(-2px);
		border-color: var(--mvp-orange-200);
		color: var(--mvp-text);
	}

	.shot {
		display: block;
		flex: none;
		border-bottom: 1px solid var(--mvp-border);
		background: var(--mvp-bg-subtle);
	}

	.shot :global(img) {
		display: block;
		width: 100%;
		height: auto;
		aspect-ratio: 16 / 10;
		object-fit: cover;
		object-position: top;
	}

	.owned-text {
		display: flex;
		flex-direction: column;
		align-items: flex-start;
		gap: var(--mvp-space-2);
		min-width: 0;
		padding: var(--mvp-space-5);
		flex: 1;
	}

	.tag {
		display: inline-block;
		padding: 0.125rem 0.625rem;
		border-radius: var(--mvp-radius-pill);
		background: var(--mvp-orange-50);
		color: var(--mvp-orange-700);
		font-size: var(--mvp-fs-eyebrow);
		font-weight: var(--mvp-fw-semibold);
		line-height: var(--mvp-lh-normal);
	}

	.name,
	.case-title {
		font-family: var(--mvp-font-heading);
		font-size: var(--mvp-fs-body-lg);
		font-weight: var(--mvp-fw-bold);
		line-height: var(--mvp-lh-snug);
		color: var(--mvp-text);
		margin: 0;
	}

	.desc,
	.case-summary {
		font-size: var(--mvp-fs-body-sm);
		line-height: var(--mvp-lh-relaxed);
		color: var(--mvp-text-muted);
		margin: 0;
	}

	.link {
		display: inline-flex;
		align-items: center;
		gap: var(--mvp-space-1);
		margin-top: auto;
		padding-top: var(--mvp-space-2);
		font-size: var(--mvp-fs-body-sm);
		font-weight: var(--mvp-fw-semibold);
		color: var(--mvp-orange-700);
	}

	.case-card {
		display: flex;
		flex-direction: column;
		align-items: flex-start;
		gap: var(--mvp-space-2);
		padding: var(--mvp-space-5);
	}

	@media (max-width: 1024px) {
		.grid {
			grid-template-columns: repeat(2, minmax(0, 1fr));
		}
	}

	@media (max-width: 640px) {
		.head {
			margin-bottom: var(--mvp-space-6);
		}

		.head--second {
			margin-top: var(--mvp-space-12);
		}

		.grid {
			grid-template-columns: 1fr;
			gap: var(--mvp-space-4);
		}

		.owned-card {
			flex-direction: row;
			align-items: flex-start;
		}

		.shot {
			width: 32%;
			margin: var(--mvp-space-4) 0 var(--mvp-space-4) var(--mvp-space-4);
			border: 1px solid var(--mvp-border);
			border-radius: var(--mvp-radius-sm);
			overflow: hidden;
		}

		.owned-text,
		.case-card {
			padding: var(--mvp-space-4);
		}
	}
</style>

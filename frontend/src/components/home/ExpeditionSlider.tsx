import { useEffect, useRef, useState, type KeyboardEvent } from 'react';
import type { HomeExpeditionCard } from '@/lib/home';
import { formatInr } from '@/lib/home';

interface ComingSoon {
  title: string;
  body: string;
  image_url?: string | null;
}

interface Props {
  expeditions: HomeExpeditionCard[];
  comingSoon?: ComingSoon | null;
  showComingSoon: boolean;
}

type Slide =
  | { kind: 'expedition'; expedition: HomeExpeditionCard }
  | { kind: 'soon'; card: ComingSoon };

function pad(value: number): string {
  return String(value).padStart(2, '0');
}

export default function ExpeditionSlider({ expeditions, comingSoon, showComingSoon }: Props) {
  const slides: Slide[] = [
    ...expeditions.map((expedition) => ({ kind: 'expedition' as const, expedition })),
    ...(showComingSoon && comingSoon ? [{ kind: 'soon' as const, card: comingSoon }] : []),
  ];
  const viewportRef = useRef<HTMLDivElement>(null);
  const [perView, setPerView] = useState(2);
  const [index, setIndex] = useState(0);
  const touchStart = useRef<number | null>(null);

  useEffect(() => {
    const media = window.matchMedia('(max-width: 767px)');
    const apply = () => setPerView(media.matches ? 1 : 2);
    apply();
    media.addEventListener('change', apply);
    return () => media.removeEventListener('change', apply);
  }, []);

  const maxIndex = Math.max(0, slides.length - perView);
  const page = Math.min(index, maxIndex);
  const pages = maxIndex + 1;

  useEffect(() => {
    if (index > maxIndex) setIndex(maxIndex);
  }, [index, maxIndex]);

  const go = (next: number) => setIndex(Math.max(0, Math.min(maxIndex, next)));

  const onKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    if (event.key === 'ArrowRight') {
      event.preventDefault();
      go(page + 1);
    } else if (event.key === 'ArrowLeft') {
      event.preventDefault();
      go(page - 1);
    }
  };

  if (slides.length === 0) return null;

  return (
    <section className="bg-secondary-900 py-[74px] text-white" aria-roledescription="carousel" aria-label="Himalayan expeditions">
      <div className="mx-auto w-full max-w-[1152px] px-4 sm:px-6 min-[1216px]:px-0">
        <div className="mb-8 flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <p className="flex items-center gap-3 text-[11px] font-bold uppercase tracking-[1.6px] text-primary-300">
              <span className="text-xs tracking-[1.2px]">04</span>
              <span className="h-px w-5 bg-primary-500" aria-hidden="true" />
              High-altitude adventures
            </p>
            <h2 className="mt-2 font-outfit text-[clamp(2rem,4vw,48px)] font-bold leading-tight tracking-[-0.03em] text-white">
              Himalayan expeditions
            </h2>
            <p className="mt-2 text-base text-[#d3deed]">
              Take on a Himalayan summit with expert mountaineering guides.
            </p>
          </div>
          <div className="flex items-center gap-3">
            <a
              href="/expeditions"
              className="inline-flex h-11 items-center rounded-lg border border-[#b3c6e4b3] px-4 text-[13px] font-semibold text-white hover:bg-white/10"
            >
              View All Expeditions <span aria-hidden="true" className="ml-1">→</span>
            </a>
            <p className="text-xs font-semibold text-[#d3deed]" aria-live="polite">
              {pad(page + 1)} / {pad(pages)}
            </p>
            <button
              type="button"
              className="flex h-11 w-11 items-center justify-center rounded-full border disabled:cursor-not-allowed"
              style={
                page === 0
                  ? { background: '#1c3653', borderColor: '#506681', color: '#91a6bf' }
                  : { background: '#F39C12', borderColor: '#F39C12', color: '#ffffff' }
              }
              onClick={() => go(page - 1)}
              disabled={page === 0}
              aria-label="Previous expeditions"
            >
              <span aria-hidden="true">‹</span>
            </button>
            <button
              type="button"
              className="flex h-11 w-11 items-center justify-center rounded-full border disabled:cursor-not-allowed"
              style={
                page >= maxIndex
                  ? { background: '#1c3653', borderColor: '#506681', color: '#91a6bf' }
                  : { background: '#F39C12', borderColor: '#F39C12', color: '#ffffff' }
              }
              onClick={() => go(page + 1)}
              disabled={page >= maxIndex}
              aria-label="Next expeditions"
            >
              <span aria-hidden="true">›</span>
            </button>
          </div>
        </div>

        <div
          ref={viewportRef}
          className="overflow-hidden focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary-400"
          tabIndex={0}
          onKeyDown={onKeyDown}
          onTouchStart={(event) => {
            touchStart.current = event.changedTouches[0]?.clientX ?? null;
          }}
          onTouchEnd={(event) => {
            if (touchStart.current == null) return;
            const delta = (event.changedTouches[0]?.clientX ?? touchStart.current) - touchStart.current;
            if (delta > 40) go(page - 1);
            if (delta < -40) go(page + 1);
            touchStart.current = null;
          }}
        >
          <div
            className="flex gap-6 transition-transform duration-300"
            style={{ transform: `translateX(calc(${page} * -1 * (100% + 1.5rem) / ${perView}))` }}
          >
            {slides.map((slide) =>
              slide.kind === 'expedition' ? (
                <article
                  key={slide.expedition.slug}
                  className="w-full shrink-0 overflow-hidden rounded-[15px] bg-white text-secondary-700 md:w-[calc((100%-1.5rem)/2)]"
                  aria-roledescription="slide"
                >
                  <a href={`/expeditions/${slide.expedition.slug}`} className="relative block h-[228px]">
                    {slide.expedition.image ? (
                      <img
                        src={slide.expedition.image}
                        alt={`${slide.expedition.name}, ${slide.expedition.location}`}
                        width="1128"
                        height="456"
                        loading="lazy"
                        decoding="async"
                        className="h-full w-full object-cover"
                      />
                    ) : (
                      <div className="h-full w-full bg-[#0d2136]" />
                    )}
                    <span className="absolute inset-0 bg-gradient-to-b from-[#091d314f] via-transparent to-[#091d31d9]" />
                    <span className="absolute left-4 top-4 rounded-md bg-primary-500 px-2.5 py-1.5 text-[13px] font-bold uppercase tracking-wide text-white shadow-sm">
                      {slide.expedition.level}
                    </span>
                    <span className="absolute bottom-4 left-5 text-[13px] font-semibold text-white">
                      {slide.expedition.location}
                    </span>
                  </a>
                  <div className="p-5">
                    <h3 className="font-outfit text-[28px] font-bold leading-8 tracking-[-0.5px]">
                      {slide.expedition.name}
                    </h3>
                    <p className="mt-2 line-clamp-2 text-sm leading-[21px] text-neutral-500">
                      {slide.expedition.short_description}
                    </p>
                    <dl className="mt-4 grid grid-cols-2 gap-3 border-t border-neutral-100 pt-4 sm:grid-cols-4">
                      <div>
                        <dt className="text-[10px] font-semibold uppercase tracking-[1px] text-neutral-500">Duration</dt>
                        <dd className="text-sm font-semibold">{slide.expedition.duration_days} days</dd>
                      </div>
                      <div>
                        <dt className="text-[10px] font-semibold uppercase tracking-[1px] text-neutral-500">Summit</dt>
                        <dd className="text-sm font-semibold">
                          {new Intl.NumberFormat('en-IN').format(slide.expedition.summit_altitude_m)} m
                        </dd>
                      </div>
                      <div>
                        <dt className="text-[10px] font-semibold uppercase tracking-[1px] text-neutral-500">Group size</dt>
                        <dd className="text-sm font-semibold">
                          {slide.expedition.group_size_min}–{slide.expedition.group_size_max}
                        </dd>
                      </div>
                      <div>
                        <dt className="text-[10px] font-semibold uppercase tracking-[1px] text-neutral-500">Rating</dt>
                        <dd className="text-sm font-semibold">
                          {slide.expedition.review_count > 0
                            ? `${slide.expedition.rating.toFixed(1)} (${slide.expedition.review_count})`
                            : '—'}
                        </dd>
                      </div>
                    </dl>
                    <div className="mt-4 flex items-end justify-between border-t border-neutral-100 pt-4">
                      <p>
                        <span className="block text-[11px] font-medium text-neutral-500">Starting from</span>
                        <span className="font-outfit text-[25px] font-bold leading-7">
                          {formatInr(slide.expedition.price_from)}
                        </span>
                      </p>
                      <a
                        href={`/expeditions/${slide.expedition.slug}`}
                        className="inline-flex items-center rounded-lg bg-primary-500 px-4 py-3 text-[13px] font-semibold text-white hover:bg-primary-600"
                      >
                        Apply Now <span aria-hidden="true" className="ml-1">↗</span>
                      </a>
                    </div>
                  </div>
                </article>
              ) : (
                <article
                  key="coming-soon"
                  className="flex w-full shrink-0 flex-col overflow-hidden rounded-[15px] bg-[#fdf8ec] text-secondary-700 md:w-[calc((100%-1.5rem)/2)]"
                  aria-roledescription="slide"
                >
                  <div className="relative h-[228px] bg-secondary-900">
                    {slide.card.image_url && (
                      <img
                        src={slide.card.image_url}
                        alt=""
                        width="1128"
                        height="456"
                        loading="lazy"
                        decoding="async"
                        className="h-full w-full object-cover opacity-70"
                      />
                    )}
                    <span className="absolute inset-0 bg-gradient-to-b from-[#1127437a] to-[#112743cc]" />
                    <span className="absolute left-5 top-5 rounded-md bg-primary-500 px-3 py-1.5 text-[11px] font-bold uppercase tracking-[1px] text-white">
                      Coming soon
                    </span>
                  </div>
                  <div className="p-6">
                    <h3 className="font-outfit text-[28px] font-bold leading-8">{slide.card.title}</h3>
                    <p className="mt-3 max-w-md text-[15px] leading-6 text-neutral-500">{slide.card.body}</p>
                  </div>
                </article>
              ),
            )}
          </div>
        </div>
      </div>
    </section>
  );
}

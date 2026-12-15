import { useRef, useState, type KeyboardEvent } from 'react';
import type { HomePayload } from '@/lib/home';

type Review = HomePayload['reviews']['items'][number];

interface Props {
  reviews: HomePayload['reviews'];
}

function Stars({ rating, size = 16 }: { rating: number; size?: number }) {
  return (
    <span className="inline-flex gap-0.5" aria-hidden="true">
      {Array.from({ length: 5 }, (_, index) => (
        <svg key={index} width={size} height={size} viewBox="0 0 20 20" className={index < Math.round(rating) ? 'text-[#f5b301]' : 'text-[#d5dbe0]'} fill="currentColor">
          <path d="M10 1.5l2.47 5.01 5.53.8-4 3.9.94 5.5L10 14.1 5.06 16.7 6 11.2 2 7.31l5.53-.8L10 1.5z" />
        </svg>
      ))}
    </span>
  );
}

function ReviewCard({ review }: { review: Review }) {
  return (
    <article className="flex h-full w-[min(85vw,352px)] shrink-0 snap-start flex-col rounded-[15px] border border-[#d6dee3] bg-white p-5 shadow-[0_3px_9px_0_#1f314512] md:w-[352px]">
      <div className="flex items-center justify-between gap-3">
        <p className="flex items-center gap-2">
          <Stars rating={review.rating} />
          <span className="text-[13px] font-semibold text-[#344251]">{review.rating.toFixed(1)}</span>
        </p>
        <span className="inline-flex h-6 items-center rounded-full bg-[#eaf8f0] px-2 text-[11px] font-semibold text-[#217348]">
          Verified
        </span>
      </div>
      <p className="mt-3 text-2xl leading-none text-primary-500" aria-hidden="true">“</p>
      <blockquote className="mt-2 line-clamp-4 text-sm leading-[22px] text-[#4f5d6c]">
        {review.text}
      </blockquote>
      <p className="mt-3 inline-flex items-center gap-2 rounded-md bg-[#ebeff6] px-2 py-1.5 text-xs font-semibold text-[#1f3c88]">
        <span className="text-[11px]" aria-hidden="true">G</span>
        Google Review
      </p>
      <div className="mt-auto flex items-center gap-3 border-t border-[#e3e8ed] pt-3">
        <span className="flex h-9 w-9 items-center justify-center rounded-full bg-[#fcecd9] text-[15px] font-bold text-primary-600">
          {review.initial}
        </span>
        <span>
          <span className="block text-[13px] font-semibold text-[#1f3c88]">{review.author_name}</span>
          {review.relative_time && <span className="block text-[11px] text-[#4f5d6c]">{review.relative_time}</span>}
        </span>
      </div>
    </article>
  );
}

export default function ReviewsPeek({ reviews }: Props) {
  const scroller = useRef<HTMLDivElement>(null);
  const [active, setActive] = useState(0);
  const items = reviews.items;

  const scrollToIndex = (index: number) => {
    const root = scroller.current;
    const card = root?.children[index] as HTMLElement | undefined;
    card?.scrollIntoView({ behavior: 'smooth', inline: 'start', block: 'nearest' });
    setActive(index);
  };

  const onScroll = () => {
    const root = scroller.current;
    if (!root) return;
    const cards = Array.from(root.children) as HTMLElement[];
    const left = root.scrollLeft;
    let nearest = 0;
    let best = Number.POSITIVE_INFINITY;
    cards.forEach((card, index) => {
      const distance = Math.abs(card.offsetLeft - left);
      if (distance < best) {
        best = distance;
        nearest = index;
      }
    });
    setActive(nearest);
  };

  const onKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    if (event.key === 'ArrowRight') {
      event.preventDefault();
      scrollToIndex(Math.min(items.length - 1, active + 1));
    } else if (event.key === 'ArrowLeft') {
      event.preventDefault();
      scrollToIndex(Math.max(0, active - 1));
    }
  };

  return (
    <section className="bg-[#f3f5f6] py-16" aria-labelledby="reviews-title">
      <div className="mx-auto w-full max-w-[1120px] px-4 sm:px-6">
        <div className="mx-auto max-w-[580px] text-center">
          <h2 id="reviews-title" className="font-outfit text-[clamp(2rem,4vw,44px)] font-bold leading-tight text-[#1f3c88]">
            What Our Trekkers Say
          </h2>
          <p className="mt-3 text-base leading-6 text-[#4f5d6c]">
            Real experiences from real adventurers. Join thousands of happy trekkers who&apos;ve explored the Himalayas with us.
          </p>
          {reviews.average_rating != null && (
            <p className="mt-3 flex items-center justify-center gap-2 text-sm text-[#4f5d6c]">
              <Stars rating={reviews.average_rating} />
              <span className="font-bold text-[#1f3c88]">{reviews.average_rating.toFixed(1)}</span>
              <span aria-hidden="true">·</span>
              <span>{reviews.total_reviews.toLocaleString('en-IN')} Google reviews</span>
            </p>
          )}
        </div>

        {items.length > 0 && (
          <>
            <div
              ref={scroller}
              className="no-scrollbar mt-8 flex snap-x snap-mandatory gap-5 overflow-x-auto scroll-px-1 pb-2 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#1f3c88]"
              tabIndex={0}
              role="region"
              aria-label="Google reviews"
              onScroll={onScroll}
              onKeyDown={onKeyDown}
            >
              {items.map((review, index) => (
                <ReviewCard key={`${review.author_name}-${review.relative_time}-${index}`} review={review} />
              ))}
            </div>

            <div className="mt-5 flex justify-center gap-2" role="tablist" aria-label="Review pages">
              {items.map((review, index) => (
                <button
                  key={`${review.author_name}-dot-${index}`}
                  type="button"
                  role="tab"
                  aria-selected={index === active}
                  aria-label={`Show review ${index + 1} of ${items.length}`}
                  className={index === active ? 'h-1.5 w-7 rounded-full bg-primary-500' : 'h-1.5 w-1.5 rounded-full bg-[#a1adb6]'}
                  onClick={() => scrollToIndex(index)}
                />
              ))}
            </div>
          </>
        )}

        <div className="mt-6 grid gap-4 rounded-[14px] border border-[#d6dee3] bg-white px-4 py-5 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <p className="font-outfit text-[31px] font-bold leading-9 text-[#1f3c88]">
              {reviews.average_rating != null ? reviews.average_rating.toFixed(1) : '—'}
            </p>
            <Stars rating={reviews.average_rating ?? 0} size={12} />
            <p className="text-xs text-[#4f5d6c]">Average Rating</p>
          </div>
          <div>
            <p className="font-outfit text-[31px] font-bold leading-9 text-[#1f3c88]">
              {reviews.total_reviews.toLocaleString('en-IN')}
            </p>
            <p className="text-xs text-[#4f5d6c]">Total Reviews</p>
          </div>
          <div>
            <p className="font-outfit text-[31px] font-bold leading-9 text-[#1f3c88]">{reviews.recommend_pct ?? 98}%</p>
            <p className="text-xs text-[#4f5d6c]">Would Recommend</p>
          </div>
          {reviews.google_review_url && (
            <a
              href={reviews.google_review_url}
              target="_blank"
              rel="noopener noreferrer"
              className="text-primary-600 no-underline hover:underline"
            >
              <span className="block text-sm font-semibold">Write a Review ↗</span>
              <span className="block text-xs text-[#4f5d6c]">on Google</span>
            </a>
          )}
        </div>
      </div>
    </section>
  );
}

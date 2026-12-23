/** The mark: a detector that learned once stays flat (dashed) while one that keeps learning dips at a
 *  change and comes back. The curve is blue because blue means ours, everywhere in the app. */

export default function Logo({ size = 28, title = "AdaptiveML Studio" }: { size?: number; title?: string }) {
  return (
    <svg className="brand-mark" width={size} height={size} viewBox="0 0 32 32" fill="none" role={title ? "img" : undefined} aria-label={title || undefined} aria-hidden={title ? undefined : true}>
      <path d="M3 19H29" stroke="var(--once)" strokeWidth="2" strokeLinecap="round" strokeDasharray="3 3.5" />
      <path d="M3 13H11C13.5 13 13.8 24 16.5 24C19.5 24 19.5 9 23 9H29" stroke="var(--ours)" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

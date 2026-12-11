export default function ResearchMateCore({
  size = 36,
  active = false,
  className = '',
  decorative = false,
}) {
  return (
    <svg
      className={`rm-core ${className}`}
      width={size}
      height={size}
      viewBox="0 0 64 64"
      fill="none"
      role={decorative ? undefined : 'img'}
      aria-label={decorative ? undefined : 'ResearchMate Core'}
      aria-hidden={decorative ? 'true' : undefined}
      data-active={active}
    >
      <g className="rm-core__orbit">
        <circle className="rm-core__ring" cx="32" cy="32" r="29" strokeDasharray="18 3 2 3" />
        <path className="rm-core__geometry" d="M32 1.8v5.5M32 56.7v5.5M1.8 32h5.5M56.7 32h5.5" />
        <path className="rm-core__geometry" d="m11 10 4 4m34 36 4 4m0-44-4 4m-34 36-4 4" />
        <path className="rm-core__geometry" d="m32 5 3.2 3.2L32 11.4l-3.2-3.2L32 5Zm0 47.6 3.2 3.2L32 59l-3.2-3.2 3.2-3.2Z" />
        <path className="rm-core__geometry" d="m5 32 3.2-3.2 3.2 3.2-3.2 3.2L5 32Zm47.6 0 3.2-3.2 3.2 3.2-3.2 3.2-3.2-3.2Z" />
      </g>
      <circle className="rm-core__ring" cx="32" cy="32" r="22.5" />
      <circle className="rm-core__inner-ring" cx="32" cy="32" r="15.5" />
      <path className="rm-core__geometry" d="M32 19.5v4.2m0 16.6v4.2m-12.5-12.5h4.2m16.6 0h4.2" />
      <path className="rm-core__geometry" d="m23.2 23.2 3 3m11.6 11.6 3 3m0-17.6-3 3m-11.6 11.6-3 3" />
      <path className="rm-core__geometry" d="M27.5 32h9m-4.5-4.5v9" />
      <circle className="rm-core__node" cx="32" cy="32" r="3.1" />
    </svg>
  )
}

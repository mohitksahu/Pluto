export default function SourceIcon({ type, size = 'w-5 h-5' }) {
  const className = `${size} shrink-0`;
  if (type === 'image') {
    return (
      <svg aria-label="Image" role="img" className={`${className} text-emerald-400`} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinejoin="round">
        <rect x="3" y="3" width="18" height="18" rx="3" />
        <circle cx="8.5" cy="8.5" r="1.5" fill="currentColor" stroke="none" />
        <path d="m3 17 5-5 4 4 5-6 4 4" />
      </svg>
    );
  }
  if (type === 'audio') {
    return (
      <svg aria-label="Audio" role="img" className={`${className} text-violet-400`} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
        <path d="M4 10v4m4-8v12m4-15v18m4-14v10m4-7v4" />
      </svg>
    );
  }
  const pdf = type === 'pdf';
  return (
    <svg aria-label={pdf ? 'PDF' : 'Text document'} role="img" className={`${className} ${pdf ? 'text-red-400' : 'text-blue-400'}`} fill="currentColor" viewBox="0 0 20 20">
      <path fillRule="evenodd" d={`M4 4a2 2 0 012-2h4.586A2 2 0 0112 2.586L15.414 6A2 2 0 0116 7.414V16a2 2 0 01-2 2H6a2 2 0 01-2-2V4z${pdf ? '' : 'M6 9h8v2H6zM6 13h8v2H6z'}`} />
    </svg>
  );
}

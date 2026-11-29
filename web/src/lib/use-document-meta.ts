import { useEffect } from 'react';

const APP_NAME = 'AICOR';
const DEFAULT_DESCRIPTION =
  'Bảng điều khiển so sánh Microsoft và Alphabet: lợi suất cổ đông, hiệu quả kinh doanh và đầu tư AI.';

function setMetaDescription(content: string) {
  let tag = document.querySelector<HTMLMetaElement>('meta[name="description"]');
  if (!tag) {
    tag = document.createElement('meta');
    tag.name = 'description';
    document.head.appendChild(tag);
  }
  tag.content = content;
}

/**
 * Route-level document metadata. The app is a single HTML document, so the
 * title and description have to follow the active page explicitly.
 */
export function useDocumentMeta(title: string, description?: string) {
  useEffect(() => {
    document.title = `${title} · ${APP_NAME}`;
    setMetaDescription(description || DEFAULT_DESCRIPTION);
  }, [title, description]);
}

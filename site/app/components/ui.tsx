import { createContext, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import type { Image } from "~/lib/types";

export function Picture({ image, sizes, eager, className }: { image: Image; sizes: string; eager?: boolean; className?: string }) {
  return (
    <img className={className} src={image.src} srcSet={image.srcset} sizes={image.srcset ? sizes : undefined} width={image.width} height={image.height}
      alt={image.alt} loading={eager ? "eager" : "lazy"} fetchPriority={eager ? "high" : undefined} decoding="async" />
  );
}

// ---------- 看大图 ----------
const ZoomContext = createContext<(image: Pick<Image, "src" | "alt">) => void>(() => {});
export const useZoom = () => useContext(ZoomContext);
export function ZoomProvider({ children }: { children: ReactNode }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [image, setImage] = useState<Pick<Image, "src" | "alt"> | null>(null);
  const [full, setFull] = useState(false);
  useEffect(() => { if (image) dialog.current?.showModal(); }, [image]);
  const close = () => dialog.current?.close();
  return (
    <ZoomContext value={(next) => { setFull(false); setImage({ src: next.src, alt: next.alt }); }}>
      {children}
      <dialog ref={dialog} className={full ? "zoom full" : "zoom"} aria-label="看大图" onClose={() => setImage(null)}
        onClick={(e) => { if (e.target === e.currentTarget) close(); }}>
        {image && <button className="zoom-image" onClick={() => setFull(!full)} aria-label={full ? "缩到整幅" : "放到原大"}><img src={image.src} alt={image.alt} /></button>}
        <button className="zoom-close" onClick={close}>关上</button>
      </dialog>
    </ZoomContext>
  );
}


import { useEffect, useRef } from 'react';

// Google's own button; it hands back a signed ID token that the server verifies.
export default function GoogleButton({ clientId, onCredential }) {
  const box = useRef(null);
  const cb = useRef(onCredential);
  cb.current = onCredential;

  useEffect(() => {
    let dead = false;
    const render = () => {
      const gid = window.google?.accounts?.id;
      if (dead || !gid || !box.current) return;
      gid.initialize({ client_id: clientId, callback: (r) => cb.current(r.credential) });
      gid.renderButton(box.current, {
        theme: document.documentElement.dataset.theme === 'light' ? 'outline' : 'filled_black',
        size: 'large', text: 'continue_with', shape: 'rectangular', width: 336,
      });
    };
    if (window.google?.accounts?.id) render();
    else {
      let s = document.querySelector('script[data-gsi]');
      if (!s) {
        s = Object.assign(document.createElement('script'), { src: 'https://accounts.google.com/gsi/client', async: true });
        s.dataset.gsi = '1';
        document.head.appendChild(s);
      }
      s.addEventListener('load', render);
    }
    return () => { dead = true; };
  }, [clientId]);

  return <div ref={box} className="min-h-[44px]" />;
}

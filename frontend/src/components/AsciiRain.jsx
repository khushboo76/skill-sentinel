import { useEffect, useRef } from 'react';

export default function AsciiRain() {
  const ref = useRef(null);

  useEffect(() => {
    const canvas = ref.current;
    const ctx = canvas.getContext('2d');
    const chars = '01{}[]<>/=+*#PYDSAGITBFS'.split('');
    let columns = [];
    let animationFrame;

    const resize = () => {
      canvas.width = window.innerWidth;
      canvas.height = window.innerHeight;
      const count = Math.floor(canvas.width / 16);
      columns = Array.from({ length: count }, () => Math.random() * -50);
    };

    const draw = () => {
      ctx.fillStyle = 'rgba(0, 0, 0, 0.08)';
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.fillStyle = '#22c55e';
      ctx.font = '16px monospace';
      columns.forEach((y, index) => {
        ctx.fillText(chars[Math.floor(Math.random() * chars.length)], index * 16, y * 16);
        columns[index] = y * 16 > canvas.height && Math.random() > 0.975 ? 0 : y + 0.5;
      });
      animationFrame = requestAnimationFrame(draw);
    };

    resize();
    window.addEventListener('resize', resize);
    draw();
    return () => {
      cancelAnimationFrame(animationFrame);
      window.removeEventListener('resize', resize);
    };
  }, []);

  return <canvas ref={ref} aria-hidden="true" className="pointer-events-none absolute inset-0 h-full w-full opacity-40" />;
}

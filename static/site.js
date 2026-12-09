(() => {
  const d = document, root = d.documentElement;
  const reduced = matchMedia('(prefers-reduced-motion:reduce)').matches;
  const isDark = () => (root.dataset.t || (matchMedia('(prefers-color-scheme:dark)').matches ? 'dark' : 'light')) === 'dark';

  // Mobile menu
  const bg = d.getElementById('bg'), nv = d.getElementById('nv');
  if (bg && nv) {
    const setOpen = open => { nv.classList.toggle('open', open); bg.setAttribute('aria-expanded', String(open)); };
    bg.onclick = () => setOpen(!nv.classList.contains('open'));
    d.addEventListener('keydown', e => { if (e.key === 'Escape' && nv.classList.contains('open')) { setOpen(false); bg.focus(); } });
  }

  // Theme toggle (the choice is remembered; aria-pressed is true while dark mode is on)
  const tg = d.getElementById('tg');
  if (tg) {
    const sync = () => tg.setAttribute('aria-pressed', String(isDark()));
    tg.onclick = () => {
      const next = isDark() ? 'light' : 'dark';
      root.dataset.t = next;
      try { localStorage.t = next; } catch (e) {}
      sync();
    };
    sync();
  }

  // Reveal on scroll
  const io = new IntersectionObserver(es => es.forEach(x => {
    if (x.isIntersecting) { x.target.classList.add('in'); io.unobserve(x.target); }
  }), { threshold: .12 });
  d.querySelectorAll('.rv').forEach(e => io.observe(e));

  // Typewriter roles
  const r = d.getElementById('rl');
  if (r) {
    const roles = JSON.parse(r.dataset.roles);
    let i = 0, j = 0, del = 0;
    if (reduced) r.textContent = roles[0];
    else (function tick() {
      const w = roles[i];
      j += del ? -1 : 1;
      r.textContent = w.slice(0, j);
      let wait = del ? 35 : 70;
      if (!del && j == w.length) { del = 1; wait = 1600; }
      else if (del && j == 0) { del = 0; i = (i + 1) % roles.length; wait = 300; }
      setTimeout(tick, wait);
    })();
  }

  // Particle canvas: only animates while it is on screen
  const c = d.getElementById('pt');
  if (c && !reduced) {
    const x = c.getContext('2d');
    let W, H, pts = [], visible = true, running = false;
    const size = () => {
      W = c.width = c.offsetWidth; H = c.height = c.offsetHeight;
      pts = Array.from({ length: Math.min(70, W / 18 | 0) }, () => ({
        x: Math.random() * W, y: Math.random() * H, vx: (Math.random() - .5) * .35, vy: (Math.random() - .5) * .35 }));
    };
    const frame = () => {
      if (!visible) { running = false; return; }
      const k = getComputedStyle(root).getPropertyValue('--ac').trim();
      x.clearRect(0, 0, W, H); x.fillStyle = k; x.strokeStyle = k;
      pts.forEach((p, a) => {
        p.x = (p.x + p.vx + W) % W; p.y = (p.y + p.vy + H) % H;
        x.globalAlpha = .8; x.beginPath(); x.arc(p.x, p.y, 1.6, 0, 6.3); x.fill();
        for (let b = a + 1; b < pts.length; b++) {
          const q = pts[b], m = Math.hypot(p.x - q.x, p.y - q.y);
          if (m < 120) { x.globalAlpha = (1 - m / 120) * .35; x.beginPath(); x.moveTo(p.x, p.y); x.lineTo(q.x, q.y); x.stroke(); }
        }
      });
      requestAnimationFrame(frame);
    };
    const start = () => { if (!running) { running = true; requestAnimationFrame(frame); } };
    size(); addEventListener('resize', size);
    new IntersectionObserver(es => { visible = es[0].isIntersecting; if (visible) start(); }).observe(c);
    start();
  }

  // Header shadow, back-to-top button, current page in the nav
  const nav = d.querySelector('.nav'), b = d.createElement('button');
  b.className = 'btn top-btn'; b.textContent = '↑'; b.setAttribute('aria-label', 'Back to top');
  b.onclick = () => scrollTo({ top: 0, behavior: 'smooth' });
  d.body.appendChild(b);
  const update = () => { if (nav) nav.classList.toggle('sc', scrollY > 30); b.classList.toggle('vis', scrollY > 600); };
  update(); addEventListener('scroll', update, { passive: true });
  d.querySelectorAll('#nv a').forEach(a => {
    const p = a.getAttribute('href');
    if (p === '/' ? location.pathname === '/' : location.pathname.startsWith(p)) a.classList.add('on');
  });
})();

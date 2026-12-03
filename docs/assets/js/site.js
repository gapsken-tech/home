(() => {
  const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const finePointer = matchMedia("(hover: hover) and (pointer: fine)").matches;

  if (!reduceMotion && finePointer) {
    document.querySelectorAll("[data-tilt]").forEach((card) => {
      card.addEventListener("pointermove", (ev) => {
        const r = card.getBoundingClientRect();
        const x = (ev.clientX - r.left) / r.width;
        const y = (ev.clientY - r.top) / r.height;
        card.style.setProperty("--ry", `${(x - 0.5) * 14}deg`);
        card.style.setProperty("--rx", `${(0.5 - y) * 14}deg`);
        card.style.setProperty("--mx", `${x * 100}%`);
        card.style.setProperty("--my", `${y * 100}%`);
      });
      card.addEventListener("pointerleave", () => {
        card.style.setProperty("--rx", "0deg");
        card.style.setProperty("--ry", "0deg");
      });
    });
  }

  // Hero planet scene: tilt it toward the pointer; it sways on its own otherwise.
  const wm = document.querySelector(".scene3d");
  const hero = document.querySelector(".hero");
  if (wm && hero && !reduceMotion) {
    const release = () => {
      wm.classList.remove("is-tracking");
      wm.style.removeProperty("--rx");
      wm.style.removeProperty("--ry");
    };
    // Listen on the whole window, like the 3D background, so the word follows the cursor
    // wherever it is while the hero is on screen.
    addEventListener("pointermove", (ev) => {
      if (ev.pointerType !== "mouse" || hero.getBoundingClientRect().bottom < 0) return;
      const x = ev.clientX / innerWidth - 0.5;
      const y = ev.clientY / innerHeight - 0.5;
      wm.classList.add("is-tracking");
      wm.style.setProperty("--ry", `${x * 44}deg`);
      wm.style.setProperty("--rx", `${10 - y * 28}deg`);
    }, { passive: true });
    document.documentElement.addEventListener("pointerleave", release);
  }

  document.querySelectorAll("[data-copy]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(btn.dataset.copy);
        btn.textContent = "Copied";
        btn.classList.add("copied");
      } catch {
        btn.textContent = "Copy failed";
      }
      setTimeout(() => {
        btn.textContent = "Copy URL";
        btn.classList.remove("copied");
      }, 1800);
    });
  });

  document.querySelectorAll("[data-year]").forEach((el) => {
    el.textContent = new Date().getFullYear();
  });
})();

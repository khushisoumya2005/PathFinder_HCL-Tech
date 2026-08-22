// LearnPath AI — shared GSAP motion layer (no build step).
// Reveals common elements on every page; hero timeline on the landing page.
// Honors prefers-reduced-motion. Safe if GSAP fails to load.

(function () {
  "use strict";

  document.documentElement.classList.add("js-anim");

  const prefersReduced = window.matchMedia(
    "(prefers-reduced-motion: reduce)"
  ).matches;

  function ready(fn) {
    if (document.readyState !== "loading") fn();
    else document.addEventListener("DOMContentLoaded", fn);
  }

  ready(function () {
    if (typeof window.gsap === "undefined") return; // CDN blocked: show content as-is
    const gsap = window.gsap;
    if (window.ScrollTrigger) gsap.registerPlugin(window.ScrollTrigger);

    // No motion: just reveal everything immediately.
    if (prefersReduced) {
      gsap.set(
        ".hero-badge, .hero-title, .hero-subtitle, .hero-actions, .hero-visual, .reveal, .stat-card, .panel, .rec-card, .roadmap-phase, .feature-card, .step, .context-item, .chat-container",
        { clearProps: "all", opacity: 1 }
      );
      return;
    }

    // ---- Landing hero entrance ----
    if (document.body.classList.contains("landing-body")) {
      const tl = gsap.timeline({
        defaults: { ease: "power3.out", duration: 0.8 },
      });
      tl.from(".hero-badge", { y: 24, opacity: 0 })
        .from(".hero-title", { y: 36, opacity: 0 }, "-=0.5")
        .from(".hero-subtitle", { y: 20, opacity: 0 }, "-=0.55")
        .from(".hero-actions", { y: 20, opacity: 0 }, "-=0.55")
        .from(
          ".hero-visual",
          { y: 40, opacity: 0, scale: 0.98 },
          "-=0.5"
        );

      // Scroll reveals
      gsap.utils.toArray(".feature-card").forEach((el, i) => {
        gsap.from(el, {
          scrollTrigger: { trigger: el, start: "top 85%" },
          y: 40,
          opacity: 0,
          duration: 0.7,
          delay: (i % 3) * 0.08,
          ease: "power3.out",
        });
      });
      gsap.from(".how-it-works h2", {
        scrollTrigger: { trigger: ".how-it-works", start: "top 80%" },
        y: 30,
        opacity: 0,
        duration: 0.7,
      });
      gsap.utils.toArray(".step").forEach((el, i) => {
        gsap.from(el, {
          scrollTrigger: { trigger: el, start: "top 88%" },
          y: 30,
          opacity: 0,
          duration: 0.6,
          delay: i * 0.08,
          ease: "power3.out",
        });
      });
    }

    // ---- In-app page entrance + scroll reveals ----
    const pageContent = document.querySelector(".page-content");
    if (pageContent) {
      gsap.from(pageContent, { opacity: 0, y: 14, duration: 0.5, ease: "power2.out" });
    }

    const revealSel = [
      ".stat-card",
      ".panel",
      ".rec-card",
      ".roadmap-phase",
      ".feature-card",
      ".step",
      ".context-item",
      ".chat-container",
      ".ob-career-card",
      ".ob-radio",
      ".profile-field",
    ];
    gsap.utils.toArray(revealSel.join(",")).forEach((el) => {
      gsap.from(el, {
        scrollTrigger: { trigger: el, start: "top 90%" },
        y: 24,
        opacity: 0,
        duration: 0.55,
        ease: "power2.out",
      });
    });

    // staggered dashboard grid
    if (document.querySelector(".dashboard-grid")) {
      gsap.from(".dashboard-grid .stat-card", {
        y: 24,
        opacity: 0,
        duration: 0.5,
        stagger: 0.08,
        ease: "power2.out",
      });
    }
  });

  // Subtle page-transition veil on internal navigation
  document.addEventListener("click", function (e) {
    const a = e.target.closest && e.target.closest("a");
    if (!a) return;
    const href = a.getAttribute("href") || "";
    if (
      href.startsWith("/") &&
      !href.startsWith("//") &&
      a.target !== "_blank" &&
      typeof window.gsap !== "undefined" &&
      !prefersReduced
    ) {
      const veil = document.querySelector(".page-transition");
      if (veil) {
        window.gsap.fromTo(
          veil,
          { autoAlpha: 0 },
          { autoAlpha: 1, duration: 0.25, ease: "power1.out" }
        );
      }
    }
  });
})();

/**
 * LibraTrack — Lightweight 60fps Interactive UX Engine
 */
(function () {
  "use strict";

  /* -------------------------------------------------------------------------
     Custom Preloader with Brand Logo (once per browser session)
     ------------------------------------------------------------------------- */
  const preloader = document.getElementById("ltPreloader");
  if (preloader) {
    if (sessionStorage.getItem("lt_loaded")) {
      preloader.remove();
    } else {
      sessionStorage.setItem("lt_loaded", "1");
      setTimeout(() => {
        preloader.classList.add("is-hidden");
        setTimeout(() => preloader.remove(), 700);
      }, 520);
    }
  }

  /* -------------------------------------------------------------------------
     Smart Scroll Progress Bar (GPU scaleX) & Morphing Sticky Header
     ------------------------------------------------------------------------- */
  const progressBar = document.getElementById("scrollProgressBar");
  const headerWrap = document.getElementById("ltHeaderWrap");
  let scrollTicking = false;

  function updateScrollUI() {
    scrollTicking = false;
    const scrollTop = window.scrollY || document.documentElement.scrollTop;
    const docHeight =
      document.documentElement.scrollHeight - document.documentElement.clientHeight;
    const ratio = docHeight > 0 ? Math.min(1, scrollTop / docHeight) : 0;
    if (progressBar) progressBar.style.transform = `scaleX(${ratio})`;
    if (headerWrap) headerWrap.classList.toggle("is-scrolled", scrollTop > 28);
  }

  window.addEventListener(
    "scroll",
    () => {
      if (!scrollTicking) {
        scrollTicking = true;
        requestAnimationFrame(updateScrollUI);
      }
    },
    { passive: true }
  );
  updateScrollUI();

  /* -------------------------------------------------------------------------
     GPU-Composited Custom Magnetic Cursor (stops RAF when idle)
     ------------------------------------------------------------------------- */
  const dot = document.getElementById("cursorDot");
  const ring = document.getElementById("cursorRing");
  const isTouch = window.matchMedia("(hover: none), (pointer: coarse)").matches;

  if (!isTouch && dot && ring) {
    let mouseX = -100, mouseY = -100;
    let ringX = -100, ringY = -100;
    let rafId = null;

    function animateCursor() {
      const dx = mouseX - ringX;
      const dy = mouseY - ringY;
      ringX += dx * 0.2;
      ringY += dy * 0.2;
      ring.style.transform = `translate3d(${ringX}px, ${ringY}px, 0) translate(-50%, -50%)`;

      if (Math.abs(dx) > 0.2 || Math.abs(dy) > 0.2) {
        rafId = requestAnimationFrame(animateCursor);
      } else {
        rafId = null;
      }
    }

    window.addEventListener(
      "mousemove",
      (e) => {
        mouseX = e.clientX;
        mouseY = e.clientY;
        document.body.classList.add("cursor-active");
        dot.style.transform = `translate3d(${mouseX}px, ${mouseY}px, 0) translate(-50%, -50%)`;
        if (!rafId) rafId = requestAnimationFrame(animateCursor);
      },
      { passive: true }
    );

    const interactiveSel = "a, button, input, select, textarea, .dock-item, label";
    document.addEventListener("mouseover", (e) => {
      if (e.target.closest(interactiveSel)) document.body.classList.add("cursor-hover");
    });
    document.addEventListener("mouseout", (e) => {
      if (e.target.closest(interactiveSel)) document.body.classList.remove("cursor-hover");
    });
  }

  /* -------------------------------------------------------------------------
     Interactive 3D Hero Book Stack Sculpture
     ------------------------------------------------------------------------- */
  const heroSculpture = document.getElementById("hero3dSculpture");
  if (heroSculpture && !isTouch) {
    const heroSection = heroSculpture.closest(".editorial-hero");
    if (heroSection) {
      heroSection.addEventListener("mousemove", (e) => {
        const rect = heroSection.getBoundingClientRect();
        const x = ((e.clientX - rect.left) / rect.width - 0.5) * 18;
        const y = ((e.clientY - rect.top) / rect.height - 0.5) * -14;
        heroSculpture.style.transform = `rotateY(${x.toFixed(1)}deg) rotateX(${y.toFixed(1)}deg)`;
      });
      heroSection.addEventListener("mouseleave", () => {
        heroSculpture.style.transform = "rotateY(0deg) rotateX(0deg)";
      });
    }
  }

  /* -------------------------------------------------------------------------
     Scroll Reveal & Animated Counter Metrics
     ------------------------------------------------------------------------- */
  const revealObserver = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        entry.target.classList.add("is-visible");
        entry.target.querySelectorAll("[data-counter]").forEach(animateCounter);
        if (entry.target.hasAttribute("data-counter")) animateCounter(entry.target);
        revealObserver.unobserve(entry.target);
      });
    },
    { threshold: 0.08 }
  );

  document.querySelectorAll(".reveal-up, [data-counter]").forEach((el) => {
    revealObserver.observe(el);
  });

  function animateCounter(el) {
    if (el.dataset.counted) return;
    el.dataset.counted = "1";
    const target = parseInt(el.dataset.counter, 10);
    if (isNaN(target)) return;
    const duration = 700;
    const startTime = performance.now();

    function step(now) {
      const progress = Math.min((now - startTime) / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 4);
      el.textContent = Math.round(eased * target).toLocaleString();
      if (progress < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }

  /* -------------------------------------------------------------------------
     Text Scramble / Decipher Effect
     ------------------------------------------------------------------------- */
  const SCRAMBLE_CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789";
  document.querySelectorAll("[data-scramble]").forEach((el) => {
    const original = el.textContent;
    let frame = 0;
    const runScramble = () => {
      let iter = 0;
      clearInterval(frame);
      frame = setInterval(() => {
        el.textContent = original
          .split("")
          .map((ch, idx) => {
            if (ch === " " || ch === "•" || ch === "—") return ch;
            if (idx < iter) return original[idx];
            return SCRAMBLE_CHARS[Math.floor(Math.random() * SCRAMBLE_CHARS.length)];
          })
          .join("");
        if (iter >= original.length) clearInterval(frame);
        iter += 0.85;
      }, 22);
    };
    setTimeout(runScramble, 180);
  });

  /* -------------------------------------------------------------------------
     Password Visibility Toggles (Auth & Profile pages)
     ------------------------------------------------------------------------- */
  document.querySelectorAll("[data-toggle-pw]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const input = document.getElementById(btn.dataset.togglePw);
      if (!input) return;
      const showing = input.type === "text";
      input.type = showing ? "password" : "text";
      const icon = btn.querySelector("i");
      if (icon) icon.className = showing ? "bi bi-eye" : "bi bi-eye-slash";
    });
  });

  /* -------------------------------------------------------------------------
     Full-Screen Editorial Menu Overlay
     ------------------------------------------------------------------------- */
  const menuOverlay = document.getElementById("editorialMenuOverlay");
  const openMenuBtn = document.getElementById("openEditorialMenu");
  const closeMenuBtn = document.getElementById("closeEditorialMenu");

  function toggleMenu(open) {
    if (!menuOverlay) return;
    menuOverlay.classList.toggle("is-open", open);
    document.body.style.overflow = open ? "hidden" : "";
  }

  if (openMenuBtn) openMenuBtn.addEventListener("click", () => toggleMenu(true));
  if (closeMenuBtn) closeMenuBtn.addEventListener("click", () => toggleMenu(false));

  /* -------------------------------------------------------------------------
     Role-Aware Command Palette (Ctrl+K / Cmd+K) backed by /api/search
     ------------------------------------------------------------------------- */
  const cmdBackdrop = document.getElementById("cmdPalette");
  const cmdInput = document.getElementById("cmdInput");
  const cmdResults = document.getElementById("cmdResults");
  let cmdDebounce = null;

  function openCmd() {
    if (!cmdBackdrop) return;
    cmdBackdrop.classList.add("is-open");
    if (cmdInput) {
      cmdInput.value = "";
      setTimeout(() => cmdInput.focus(), 50);
    }
    fetchCmdResults("");
  }

  function closeCmd() {
    if (!cmdBackdrop) return;
    cmdBackdrop.classList.remove("is-open");
  }

  document.querySelectorAll("[data-open-cmd]").forEach((btn) => {
    btn.addEventListener("click", openCmd);
  });

  if (cmdBackdrop) {
    cmdBackdrop.addEventListener("click", (e) => {
      if (e.target === cmdBackdrop) closeCmd();
    });
  }

  document.addEventListener("keydown", (e) => {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
      if (!cmdBackdrop) return;
      e.preventDefault();
      if (cmdBackdrop.classList.contains("is-open")) closeCmd();
      else openCmd();
    } else if (e.key === "Escape") {
      closeCmd();
      toggleMenu(false);
    }
  });

  async function fetchCmdResults(query) {
    if (!cmdResults) return;
    try {
      const resp = await fetch(`/api/search?q=${encodeURIComponent(query)}`);
      const data = await resp.json();
      const isStudent = data.role === "student";
      const catalogBase = isStudent ? "/student/catalog" : "/books";
      let html = "";

      if (data.books && data.books.length) {
        html += `<div class="cmd-section-title">Books</div>`;
        data.books.forEach((b) => {
          html += `
            <a class="cmd-item" href="${catalogBase}?q=${encodeURIComponent(b.ISBN)}">
              <div>
                <div class="fw-semibold">${escapeHtml(b.title)}</div>
                <div class="small text-muted">${escapeHtml(b.author)} &middot; <code>${escapeHtml(b.ISBN)}</code></div>
              </div>
              <span class="badge ${b.available > 0 ? "badge-cobalt" : "badge-tangerine"}">${b.available}/${b.total} avail</span>
            </a>`;
        });
      }

      if (!isStudent && data.members && data.members.length) {
        html += `<div class="cmd-section-title mt-2">Members</div>`;
        data.members.forEach((m) => {
          html += `
            <a class="cmd-item" href="/members/${encodeURIComponent(m.id)}">
              <div>
                <div class="fw-semibold">${escapeHtml(m.name)}</div>
                <div class="small text-muted">${escapeHtml(m.registrationNo)} &middot; ${escapeHtml(m.department)}</div>
              </div>
              <i class="bi bi-arrow-right-short fs-5"></i>
            </a>`;
        });
      }

      if (data.categories && data.categories.length) {
        html += `<div class="cmd-section-title mt-2">Subject Shelves</div>`;
        data.categories.forEach((c) => {
          html += `
            <a class="cmd-item" href="${catalogBase}?category_id=${encodeURIComponent(c.id)}">
              <div class="fw-semibold">${escapeHtml(c.name)}</div>
              <span class="badge badge-oat">${c.bookCount} books</span>
            </a>`;
        });
      }

      if (!html) {
        html = `<div class="text-center text-muted py-4 small">No matching records found.</div>`;
      }

      if (isStudent) {
        html += `
          <div class="cmd-section-title mt-2">Quick Navigation</div>
          <div class="d-flex flex-wrap gap-2 px-2 pb-1">
            <a class="filter-pill-chip" href="/student/catalog?available_only=1"><i class="bi bi-book"></i> Available Books</a>
            <a class="filter-pill-chip" href="/student/loans"><i class="bi bi-bookmark-check"></i> My Loans</a>
            <a class="filter-pill-chip" href="/profile"><i class="bi bi-person-gear"></i> Profile Settings</a>
          </div>`;
      } else {
        html += `
          <div class="cmd-section-title mt-2">Quick Navigation</div>
          <div class="d-flex flex-wrap gap-2 px-2 pb-1">
            <a class="filter-pill-chip" href="/borrow"><i class="bi bi-arrow-left-right"></i> Circulation Desk</a>
            <a class="filter-pill-chip" href="/reports"><i class="bi bi-bar-chart-line"></i> Library Insights</a>
            <a class="filter-pill-chip" href="/profile"><i class="bi bi-person-gear"></i> Profile Settings</a>
          </div>`;
      }

      cmdResults.innerHTML = html;
    } catch {
      cmdResults.innerHTML = `<div class="text-center text-muted py-3 small">Search temporarily unavailable.</div>`;
    }
  }

  if (cmdInput) {
    cmdInput.addEventListener("input", () => {
      clearTimeout(cmdDebounce);
      cmdDebounce = setTimeout(() => fetchCmdResults(cmdInput.value.trim()), 150);
    });
  }

  function escapeHtml(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  /* -------------------------------------------------------------------------
     Minimalist Glass Toast Notifications
     ------------------------------------------------------------------------- */
  document.querySelectorAll(".lt-toast").forEach((toast) => {
    setTimeout(() => {
      toast.style.transition = "opacity 0.35s ease, transform 0.35s ease";
      toast.style.opacity = "0";
      toast.style.transform = "translateX(24px)";
      setTimeout(() => toast.remove(), 380);
    }, 5000);
  });

  window.showToast = function (message, variant = "success") {
    let stack = document.querySelector(".lt-toast-stack");
    if (!stack) {
      stack = document.createElement("div");
      stack.className = "lt-toast-stack";
      document.body.appendChild(stack);
    }
    const toast = document.createElement("div");
    toast.className = `lt-toast ${variant === "danger" ? "is-danger" : ""}`;
    toast.innerHTML = `
      <i class="bi ${variant === "danger" ? "bi-exclamation-triangle-fill text-danger" : "bi-check-circle-fill"}" style="color: var(--tangerine);"></i>
      <div class="small fw-semibold">${escapeHtml(message)}</div>
      <div class="lt-toast-progress"></div>`;
    stack.appendChild(toast);
    setTimeout(() => {
      toast.style.opacity = "0";
      setTimeout(() => toast.remove(), 350);
    }, 3400);
  };

  /* -------------------------------------------------------------------------
     Books Page View Switcher (Cards vs Table) & Quick-View Book Drawer
     ------------------------------------------------------------------------- */
  const viewCardsBtn = document.getElementById("viewCardsBtn");
  const viewTableBtn = document.getElementById("viewTableBtn");
  const booksCardGrid = document.getElementById("booksCardGrid");
  const booksTableWrap = document.getElementById("booksTableWrap");

  if (viewCardsBtn && viewTableBtn && booksCardGrid && booksTableWrap) {
    const setBooksView = (mode) => {
      const isCards = mode === "cards";
      booksCardGrid.classList.toggle("d-none", !isCards);
      booksTableWrap.classList.toggle("d-none", isCards);
      viewCardsBtn.classList.toggle("active", isCards);
      viewTableBtn.classList.toggle("active", !isCards);
      localStorage.setItem("lt_books_view", mode);
    };
    viewCardsBtn.addEventListener("click", () => setBooksView("cards"));
    viewTableBtn.addEventListener("click", () => setBooksView("table"));
    setBooksView(localStorage.getItem("lt_books_view") || "cards");
  }

  document.querySelectorAll("[data-quickview-book]").forEach((trigger) => {
    trigger.addEventListener("click", () => {
      const titleEl = document.getElementById("qvTitle");
      const authorEl = document.getElementById("qvAuthor");
      const isbnEl = document.getElementById("qvIsbn");
      const catEl = document.getElementById("qvCategory");
      const copiesEl = document.getElementById("qvCopies");
      const barEl = document.getElementById("qvBar");

      const avail = parseInt(trigger.dataset.avail || "0", 10);
      const total = parseInt(trigger.dataset.total || "1", 10);
      const pct = total > 0 ? Math.round((avail / total) * 100) : 0;

      if (titleEl) titleEl.textContent = trigger.dataset.title || "";
      if (authorEl) authorEl.textContent = trigger.dataset.author || "";
      if (isbnEl) isbnEl.textContent = trigger.dataset.isbn || "";
      if (catEl) catEl.textContent = trigger.dataset.category || "";
      if (copiesEl) copiesEl.textContent = `${avail} of ${total} copies available`;
      if (barEl) barEl.style.width = `${pct}%`;
    });
  });

  /* -------------------------------------------------------------------------
     Interactive Loan Duration Slider (Circulation Desk)
     ------------------------------------------------------------------------- */
  const loanSlider = document.getElementById("loanDaysSlider");
  const loanDaysLabel = document.getElementById("loanDaysLabel");
  const issueDateInput = document.getElementById("issueDateInput");
  const dueDateInput = document.getElementById("dueDateInput");

  function syncDueDateFromSlider() {
    if (!loanSlider || !issueDateInput || !dueDateInput) return;
    const days = parseInt(loanSlider.value, 10) || 14;
    if (loanDaysLabel) loanDaysLabel.textContent = `${days} days`;
    if (issueDateInput.value) {
      const base = new Date(issueDateInput.value + "T00:00:00");
      base.setDate(base.getDate() + days);
      const yyyy = base.getFullYear();
      const mm = String(base.getMonth() + 1).padStart(2, "0");
      const dd = String(base.getDate()).padStart(2, "0");
      dueDateInput.value = `${yyyy}-${mm}-${dd}`;
    }
  }

  if (loanSlider) {
    loanSlider.addEventListener("input", syncDueDateFromSlider);
    if (issueDateInput) issueDateInput.addEventListener("change", syncDueDateFromSlider);
  }

  /* -------------------------------------------------------------------------
     Signature / Monogram Pad (Circulation Desk)
     ------------------------------------------------------------------------- */
  const sigCanvas = document.getElementById("signatureCanvas");
  const clearSigBtn = document.getElementById("clearSignatureBtn");
  if (sigCanvas) {
    const ctx = sigCanvas.getContext("2d");
    let drawing = false;

    const resizeCanvas = () => {
      const ratio = window.devicePixelRatio || 1;
      const rect = sigCanvas.getBoundingClientRect();
      sigCanvas.width = rect.width * ratio;
      sigCanvas.height = rect.height * ratio;
      ctx.scale(ratio, ratio);
      ctx.strokeStyle = "#1739C0";
      ctx.lineWidth = 2.2;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
    };
    resizeCanvas();

    const getPos = (e) => {
      const rect = sigCanvas.getBoundingClientRect();
      const pt = e.touches ? e.touches[0] : e;
      return { x: pt.clientX - rect.left, y: pt.clientY - rect.top };
    };

    const startDraw = (e) => {
      drawing = true;
      const p = getPos(e);
      ctx.beginPath();
      ctx.moveTo(p.x, p.y);
    };
    const moveDraw = (e) => {
      if (!drawing) return;
      e.preventDefault();
      const p = getPos(e);
      ctx.lineTo(p.x, p.y);
      ctx.stroke();
    };
    const endDraw = () => {
      drawing = false;
    };

    sigCanvas.addEventListener("mousedown", startDraw);
    sigCanvas.addEventListener("mousemove", moveDraw);
    window.addEventListener("mouseup", endDraw);
    sigCanvas.addEventListener("touchstart", startDraw, { passive: false });
    sigCanvas.addEventListener("touchmove", moveDraw, { passive: false });
    window.addEventListener("touchend", endDraw);

    if (clearSigBtn) {
      clearSigBtn.addEventListener("click", () => {
        ctx.clearRect(0, 0, sigCanvas.width, sigCanvas.height);
      });
    }
  }
})();

(() => {
  "use strict";

  const ORDER_STORAGE_KEY = "bashnotes_order_v1";
  const CATEGORY_ORDER_STORAGE_KEY = "bashnotes_category_order_v1";

  const state = {
    notes: [],
    defaultCategories: [],
    noteOrder: [],
    categoryOrder: [],
    draggedId: null,
    draggedCategory: null,
    activeId: null,
    query: "",
    openCategories: new Set(),
  };

  const els = {
    sidebar: document.getElementById("sidebar"),
    overlay: document.getElementById("overlay"),
    menuOpenBtn: document.getElementById("menu-open-btn"),
    menuCloseBtn: document.getElementById("menu-close-btn"),
    homeLink: document.getElementById("home-link"),
    mobileHomeLink: document.getElementById("mobile-home-link"),
    searchInput: document.getElementById("search-input"),
    searchClearBtn: document.getElementById("search-clear-btn"),
    accordionAll: document.getElementById("accordion-all"),
    accordionCategories: document.getElementById("accordion-categories"),
    allCount: document.getElementById("all-count"),
    categoryCount: document.getElementById("category-count"),
    allNoteList: document.getElementById("all-note-list"),
    categoryList: document.getElementById("category-list"),
    noResults: document.getElementById("no-results"),
    content: document.getElementById("content"),
    noteView: document.getElementById("note-view"),
    noteTitle: document.getElementById("note-title"),
    noteCategories: document.getElementById("note-categories"),
    noteBody: document.getElementById("note-body"),
    homeView: document.getElementById("home-view"),
    homeSummary: document.getElementById("home-summary"),
    homeCategories: document.getElementById("home-categories"),
    homeNoteList: document.getElementById("home-note-list"),
    errorState: document.getElementById("error-state"),
  };

  function isMobile() {
    return window.matchMedia("(max-width: 768px)").matches;
  }

  function openDrawer() {
    els.sidebar.classList.add("open");
    els.overlay.hidden = false;
    els.menuOpenBtn.setAttribute("aria-expanded", "true");
  }

  function closeDrawer() {
    els.sidebar.classList.remove("open");
    els.overlay.hidden = true;
    els.menuOpenBtn.setAttribute("aria-expanded", "false");
  }

  function sortNotesJa(list) {
    return [...list].sort((a, b) => a.title.localeCompare(b.title, "ja"));
  }

  function loadOrder() {
    try {
      const raw = localStorage.getItem(ORDER_STORAGE_KEY);
      if (!raw) return [];
      const parsed = JSON.parse(raw);
      return Array.isArray(parsed) ? parsed : [];
    } catch {
      return [];
    }
  }

  function saveOrder() {
    try {
      localStorage.setItem(ORDER_STORAGE_KEY, JSON.stringify(state.noteOrder));
    } catch {
      // ignore storage errors
    }
  }

  function syncOrderWithNotes() {
    const validIds = new Set(state.notes.map((n) => n.id));
    const nextOrder = state.noteOrder.filter((id) => validIds.has(id));
    const seen = new Set(nextOrder);

    for (const note of sortNotesJa(state.notes)) {
      if (!seen.has(note.id)) {
        nextOrder.push(note.id);
        seen.add(note.id);
      }
    }

    state.noteOrder = nextOrder;
  }

  function sortNotesByOrder(list) {
    const pos = new Map();
    state.noteOrder.forEach((id, index) => pos.set(id, index));

    return [...list].sort((a, b) => {
      const ia = pos.has(a.id) ? pos.get(a.id) : Number.MAX_SAFE_INTEGER;
      const ib = pos.has(b.id) ? pos.get(b.id) : Number.MAX_SAFE_INTEGER;
      if (ia !== ib) return ia - ib;
      return a.title.localeCompare(b.title, "ja");
    });
  }

  function moveNoteToTop(id) {
    state.noteOrder = [id, ...state.noteOrder.filter((item) => item !== id)];
    saveOrder();
  }

  function moveNoteRelative(draggedId, targetId, placeAfter) {
    if (!draggedId || !targetId || draggedId === targetId) return;

    const filtered = state.noteOrder.filter((item) => item !== draggedId);
    const targetIndex = filtered.indexOf(targetId);
    if (targetIndex === -1) return;

    const insertIndex = placeAfter ? targetIndex + 1 : targetIndex;
    filtered.splice(insertIndex, 0, draggedId);
    state.noteOrder = filtered;
    saveOrder();

    renderSidebar();
    if (!els.homeView.hidden) {
      renderHome();
    }
  }

  function loadCategoryOrder() {
    try {
      const raw = localStorage.getItem(CATEGORY_ORDER_STORAGE_KEY);
      if (!raw) return [];
      const parsed = JSON.parse(raw);
      return Array.isArray(parsed) ? parsed : [];
    } catch {
      return [];
    }
  }

  function saveCategoryOrder() {
    try {
      localStorage.setItem(
        CATEGORY_ORDER_STORAGE_KEY,
        JSON.stringify(state.categoryOrder)
      );
    } catch {
      // ignore storage errors
    }
  }

  function getOrderedCategories(notes) {
    const present = new Set();
    for (const n of notes) {
      for (const c of n.categories) {
        present.add(c);
      }
    }

    const ordered = [];
    for (const c of state.categoryOrder) {
      if (present.has(c)) {
        ordered.push(c);
        present.delete(c);
      }
    }

    for (const c of state.defaultCategories) {
      if (present.has(c)) {
        ordered.push(c);
        present.delete(c);
      }
    }

    const extras = [...present].sort((a, b) => a.localeCompare(b, "ja"));
    return [...ordered, ...extras];
  }

  function moveCategoryRelative(draggedCategory, targetCategory, placeAfter) {
    if (!draggedCategory || !targetCategory || draggedCategory === targetCategory) {
      return;
    }

    const currentOrder = getOrderedCategories(state.notes);
    const filtered = currentOrder.filter((item) => item !== draggedCategory);
    const targetIndex = filtered.indexOf(targetCategory);
    if (targetIndex === -1) return;

    const insertIndex = placeAfter ? targetIndex + 1 : targetIndex;
    filtered.splice(insertIndex, 0, draggedCategory);
    state.categoryOrder = filtered;
    saveCategoryOrder();

    renderSidebar();
    if (!els.homeView.hidden) {
      renderHome();
    }
  }

  function filterNotes(query) {
    const terms = query
      .trim()
      .toLowerCase()
      .split(/\s+/)
      .filter(Boolean);

    if (terms.length === 0) {
      return state.notes;
    }

    return state.notes.filter((note) => {
      const target = note.searchText.toLowerCase();
      return terms.every((term) => target.includes(term));
    });
  }

  function clearDragClasses() {
    const items = els.sidebar.querySelectorAll(".note-link, .category-summary");
    for (const el of items) {
      el.classList.remove("dragging", "drag-over-top", "drag-over-bottom");
    }
  }

  function createNoteButton(note) {
    const li = document.createElement("li");
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "note-link";
    btn.dataset.noteId = note.id;

    const textSpan = document.createElement("span");
    textSpan.className = "note-link-text";
    textSpan.textContent = note.title;
    btn.appendChild(textSpan);

    if (note.id === state.activeId) {
      btn.classList.add("active");
    }

    function startScroll() {
      const overflow = textSpan.scrollWidth - textSpan.clientWidth;
      if (overflow > 2) {
        const duration = Math.max(1.2, overflow / 55);
        btn.style.setProperty("--scroll-distance", `-${overflow + 8}px`);
        btn.style.setProperty("--scroll-duration", `${duration.toFixed(2)}s`);
        btn.classList.add("is-scrolling");
      }
    }

    function stopScroll() {
      btn.classList.remove("is-scrolling");
      btn.style.removeProperty("--scroll-distance");
      btn.style.removeProperty("--scroll-duration");
    }

    btn.addEventListener("mouseenter", startScroll);
    btn.addEventListener("mouseleave", stopScroll);

    const isSearching = state.query.trim().length > 0;
    if (!isSearching) {
      btn.draggable = true;

      btn.addEventListener("dragstart", (event) => {
        stopScroll();
        state.draggedId = note.id;
        btn.classList.add("dragging");
        if (event.dataTransfer) {
          event.dataTransfer.effectAllowed = "move";
          event.dataTransfer.setData("text/plain", note.id);
        }
      });

      btn.addEventListener("dragover", (event) => {
        if (!state.draggedId || state.draggedId === note.id) return;
        event.preventDefault();
        if (event.dataTransfer) {
          event.dataTransfer.dropEffect = "move";
        }
        const rect = btn.getBoundingClientRect();
        const isBottom = event.clientY > rect.top + rect.height / 2;
        btn.classList.toggle("drag-over-top", !isBottom);
        btn.classList.toggle("drag-over-bottom", isBottom);
      });

      btn.addEventListener("dragleave", () => {
        btn.classList.remove("drag-over-top", "drag-over-bottom");
      });

      btn.addEventListener("drop", (event) => {
        event.preventDefault();
        const draggedId =
          state.draggedId ||
          (event.dataTransfer ? event.dataTransfer.getData("text/plain") : "");
        const rect = btn.getBoundingClientRect();
        const placeAfter = event.clientY > rect.top + rect.height / 2;
        clearDragClasses();
        state.draggedId = null;
        moveNoteRelative(draggedId, note.id, placeAfter);
      });

      btn.addEventListener("dragend", () => {
        state.draggedId = null;
        clearDragClasses();
      });
    }

    btn.addEventListener("click", () => {
      selectNote(note.id, true, true);
    });
    li.appendChild(btn);
    return li;
  }

  function renderSidebar() {
    const filtered = sortNotesByOrder(filterNotes(state.query));
    const isSearching = state.query.trim().length > 0;

    // All notes list
    els.allNoteList.innerHTML = "";
    for (const note of filtered) {
      els.allNoteList.appendChild(createNoteButton(note));
    }
    els.allCount.textContent = String(filtered.length);

    // Category groups
    els.categoryList.innerHTML = "";
    const categories = getOrderedCategories(filtered);
    els.categoryCount.textContent = String(categories.length);

    for (const category of categories) {
      const matching = filtered.filter((n) => n.categories.includes(category));
      if (matching.length === 0) continue;

      const details = document.createElement("details");
      details.className = "category-group";
      details.dataset.category = category;
      if (isSearching || state.openCategories.has(category)) {
        details.open = true;
      }

      details.addEventListener("toggle", () => {
        if (isSearching) return;
        if (details.open) {
          state.openCategories.add(category);
        } else {
          state.openCategories.delete(category);
        }
      });

      const summary = document.createElement("summary");
      summary.className = "category-summary";

      const labelSpan = document.createElement("span");
      labelSpan.textContent = category;

      const countSpan = document.createElement("span");
      countSpan.className = "count-badge";
      countSpan.textContent = String(matching.length);

      summary.appendChild(labelSpan);
      summary.appendChild(countSpan);

      if (!isSearching) {
        summary.draggable = true;

        summary.addEventListener("dragstart", (event) => {
          event.stopPropagation();
          state.draggedCategory = category;
          summary.classList.add("dragging");
          if (event.dataTransfer) {
            event.dataTransfer.effectAllowed = "move";
            event.dataTransfer.setData("text/plain", category);
          }
        });

        summary.addEventListener("dragover", (event) => {
          if (!state.draggedCategory || state.draggedCategory === category) {
            return;
          }
          event.preventDefault();
          if (event.dataTransfer) {
            event.dataTransfer.dropEffect = "move";
          }
          const rect = summary.getBoundingClientRect();
          const isBottom = event.clientY > rect.top + rect.height / 2;
          summary.classList.toggle("drag-over-top", !isBottom);
          summary.classList.toggle("drag-over-bottom", isBottom);
        });

        summary.addEventListener("dragleave", () => {
          summary.classList.remove("drag-over-top", "drag-over-bottom");
        });

        summary.addEventListener("drop", (event) => {
          if (!state.draggedCategory) return;
          event.preventDefault();
          const draggedCategory = state.draggedCategory;
          const rect = summary.getBoundingClientRect();
          const placeAfter = event.clientY > rect.top + rect.height / 2;
          clearDragClasses();
          state.draggedCategory = null;
          moveCategoryRelative(draggedCategory, category, placeAfter);
        });

        summary.addEventListener("dragend", () => {
          state.draggedCategory = null;
          clearDragClasses();
        });
      }

      const ul = document.createElement("ul");
      ul.className = "note-list";
      for (const note of matching) {
        ul.appendChild(createNoteButton(note));
      }

      details.appendChild(summary);
      details.appendChild(ul);
      els.categoryList.appendChild(details);
    }

    if (isSearching) {
      els.accordionAll.open = true;
      els.accordionCategories.open = true;
    }

    els.noResults.hidden = filtered.length > 0;
  }

  function updateActiveHighlight() {
    const buttons = els.sidebar.querySelectorAll(".note-link");
    for (const btn of buttons) {
      btn.classList.toggle("active", btn.dataset.noteId === state.activeId);
    }
  }

  function renderHome() {
    const sorted = sortNotesByOrder(state.notes);
    const categories = getOrderedCategories(sorted);

    els.homeSummary.textContent = `全 ${sorted.length} 件・${categories.length} カテゴリ`;

    els.homeCategories.innerHTML = "";
    for (const category of categories) {
      const count = sorted.filter((n) => n.categories.includes(category)).length;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "category-tag";
      btn.textContent = `${category} (${count})`;
      btn.addEventListener("click", () => {
        focusCategory(category);
      });
      els.homeCategories.appendChild(btn);
    }

    els.homeNoteList.innerHTML = "";
    for (const note of sorted) {
      const li = document.createElement("li");
      li.className = "home-note-item";

      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "home-note-btn";
      btn.addEventListener("click", () => {
        selectNote(note.id, true, true);
      });

      const nameSpan = document.createElement("span");
      nameSpan.className = "home-note-name";
      nameSpan.textContent = note.title;

      const categoriesSpan = document.createElement("span");
      categoriesSpan.className = "home-note-categories";
      for (const category of note.categories) {
        const chip = document.createElement("span");
        chip.className = "home-note-category-chip";
        chip.textContent = category;
        categoriesSpan.appendChild(chip);
      }

      btn.appendChild(nameSpan);
      btn.appendChild(categoriesSpan);
      li.appendChild(btn);
      els.homeNoteList.appendChild(li);
    }
  }

  function showHome(updateHash) {
    state.activeId = null;
    updateActiveHighlight();
    renderHome();

    els.noteView.hidden = true;
    els.errorState.hidden = true;
    els.homeView.hidden = false;
    document.title = "BashNotes - コマンド辞典";

    if (updateHash && window.location.hash) {
      history.pushState(
        null,
        "",
        window.location.pathname + window.location.search
      );
    }

    if (isMobile()) {
      closeDrawer();
    }

    els.content.scrollTop = 0;
    window.scrollTo(0, 0);
  }

  function renderNote(note) {
    if (!note) {
      showHome(false);
      return;
    }

    els.homeView.hidden = true;
    els.errorState.hidden = true;
    els.noteView.hidden = false;
    els.noteTitle.textContent = note.title;
    document.title = `${note.title} - BashNotes`;

    els.noteCategories.innerHTML = "";
    for (const category of note.categories) {
      const tag = document.createElement("button");
      tag.type = "button";
      tag.className = "category-tag";
      tag.textContent = category;
      tag.addEventListener("click", () => {
        focusCategory(category);
      });
      els.noteCategories.appendChild(tag);
    }

    els.noteBody.innerHTML = note.html;
    els.content.scrollTop = 0;
    window.scrollTo(0, 0);
  }

  function focusCategory(category) {
    state.openCategories.add(category);
    els.accordionCategories.open = true;
    renderSidebar();
    if (isMobile()) {
      openDrawer();
    }
    const target = els.categoryList.querySelector(
      `details[data-category="${CSS.escape(category)}"]`
    );
    if (target) {
      target.scrollIntoView({ block: "nearest", behavior: "smooth" });
    }
  }

  function selectNote(id, updateHash, promote = false) {
    const note = state.notes.find((n) => n.id === id);
    if (!note) return;

    state.activeId = note.id;
    if (promote) {
      moveNoteToTop(note.id);
      renderSidebar();
    } else {
      updateActiveHighlight();
    }
    renderNote(note);

    if (updateHash) {
      const nextHash = `#${encodeURIComponent(note.id)}`;
      if (window.location.hash !== nextHash) {
        window.location.hash = nextHash;
      }
    }

    if (isMobile()) {
      closeDrawer();
    }
  }

  function getIdFromHash() {
    const raw = window.location.hash.replace(/^#/, "");
    if (!raw || raw === "top") return null;
    try {
      return decodeURIComponent(raw);
    } catch {
      return raw;
    }
  }

  function handleHashChange() {
    const id = getIdFromHash();
    if (id && state.notes.some((n) => n.id === id)) {
      selectNote(id, false);
    } else {
      showHome(false);
    }
  }

  async function copyText(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      await navigator.clipboard.writeText(text);
      return;
    }
    const textarea = document.createElement("textarea");
    textarea.value = text;
    textarea.setAttribute("readonly", "");
    textarea.style.position = "fixed";
    textarea.style.opacity = "0";
    document.body.appendChild(textarea);
    textarea.select();
    document.execCommand("copy");
    document.body.removeChild(textarea);
  }

  function bindEvents() {
    els.menuOpenBtn.addEventListener("click", openDrawer);
    els.menuCloseBtn.addEventListener("click", closeDrawer);
    els.overlay.addEventListener("click", closeDrawer);

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && els.sidebar.classList.contains("open")) {
        closeDrawer();
      }
    });

    els.searchInput.addEventListener("input", () => {
      state.query = els.searchInput.value;
      els.searchClearBtn.hidden = state.query.length === 0;
      renderSidebar();
    });

    els.searchClearBtn.addEventListener("click", () => {
      els.searchInput.value = "";
      state.query = "";
      els.searchClearBtn.hidden = true;
      renderSidebar();
      els.searchInput.focus();
    });

    els.homeLink.addEventListener("click", (event) => {
      event.preventDefault();
      showHome(true);
    });

    els.mobileHomeLink.addEventListener("click", (event) => {
      event.preventDefault();
      showHome(true);
    });

    els.noteBody.addEventListener("click", async (event) => {
      const btn = event.target.closest(".copy-btn");
      if (!btn) return;
      const block = btn.closest(".code-block");
      const codeEl = block ? block.querySelector("pre code") : null;
      if (!codeEl) return;

      try {
        await copyText(codeEl.textContent || "");
        if (btn._copyTimer) {
          clearTimeout(btn._copyTimer);
        }
        btn.textContent = "コピー完了";
        btn.classList.add("copied");
        btn._copyTimer = setTimeout(() => {
          btn.textContent = "コピー";
          btn.classList.remove("copied");
          btn._copyTimer = null;
        }, 1500);
      } catch (err) {
        console.error("Failed to copy code:", err);
      }
    });

    window.addEventListener("hashchange", handleHashChange);
  }

  async function init() {
    bindEvents();
    try {
      const response = await fetch("./notes.json", { cache: "no-cache" });
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }
      const data = await response.json();
      state.defaultCategories = Array.isArray(data.defaultCategories)
        ? data.defaultCategories
        : [];
      state.notes = Array.isArray(data.notes) ? data.notes : [];
      state.noteOrder = loadOrder();
      state.categoryOrder = loadCategoryOrder();
      syncOrderWithNotes();

      renderSidebar();

      const hashId = getIdFromHash();
      const target = state.notes.find((n) => n.id === hashId);

      if (target) {
        selectNote(target.id, false);
      } else {
        showHome(false);
      }
    } catch (error) {
      els.homeView.hidden = true;
      els.noteView.hidden = true;
      els.errorState.hidden = false;
      els.errorState.textContent = "データの読み込みに失敗しました。";
      console.error("Failed to load notes.json:", error);
    }
  }

  init();
})();

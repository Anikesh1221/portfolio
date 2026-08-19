"use strict";

/**
 * Premium portfolio interactions.
 *
 * SECURITY NOTE: project data comes from the backend API and is treated
 * as untrusted (an admin could type anything into the dashboard). Project
 * cards are built with document.createElement / textContent, never
 * innerHTML, so no field can inject markup or scripts. Static content
 * authored directly in this file (skills, services, about highlights)
 * is safe to template as HTML since it never comes from user input.
 */

const API_BASE_URL = window.APP_CONFIG.API_BASE_URL;
const prefersReducedMotionQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
const canAnimate = !prefersReducedMotionQuery.matches;

/* =========================================================
   ABOUT HIGHLIGHTS
   ========================================================= */
const ABOUT_HIGHLIGHTS = [
  { icon: "01", title: "Python Developer", desc: "Building clean, scalable and practical Python applications." },
  { icon: "02", title: "Machine Learning", desc: "Turning real-world data into useful predictive solutions." },
  { icon: "03", title: "FastAPI Backend", desc: "Deploying machine learning models through modern APIs." },
  { icon: "04", title: "Problem Solver", desc: "From understanding the problem to delivering the final solution." },
];

function renderAboutHighlights() {
  const container = document.getElementById("aboutHighlights");
  if (!container) return;

  container.innerHTML = ABOUT_HIGHLIGHTS.map((item, index) => `
    <article class="about-highlight-card reveal" style="--delay:${index * 90}ms">
      <span class="card-number">${item.icon}</span>
      <div class="card-icon"><span></span></div>
      <h3>${item.title}</h3>
      <p>${item.desc}</p>
      <span class="card-line"></span>
    </article>
  `).join("");
}

/* =========================================================
   SKILLS
   ========================================================= */
const SKILL_CATEGORIES = [
  { title: "Programming", icon: "&#x2318;", skills: ["Python", "C", "HTML", "CSS", "JavaScript"] },
  { title: "Machine Learning", icon: "&#x2726;", skills: ["Machine Learning", "Deep Learning", "NLP", "Predictive Modeling", "Scikit-learn", "TensorFlow", "Keras"] },
  { title: "Data & Analytics", icon: "&#x25c8;", skills: ["Pandas", "NumPy", "Data Analysis", "EDA", "Data Preprocessing", "Data Visualization"] },
  { title: "Backend & Tools", icon: "&#x25c9;", skills: ["FastAPI", "Flask", "Streamlit", "PostgreSQL", "Git", "GitHub"] },
];

function renderSkills() {
  const grid = document.getElementById("skillsGrid");
  if (!grid) return;

  grid.innerHTML = SKILL_CATEGORIES.map((category, index) => `
    <article class="skill-category reveal" style="--delay:${index * 90}ms">
      <div class="skill-top">
        <div class="skill-icon">${category.icon}</div>
        <span class="skill-count">${String(category.skills.length).padStart(2, "0")}</span>
      </div>
      <h3>${category.title}</h3>
      <div class="skill-tags">
        ${category.skills.map((skill) => `<span class="skill-tag">${skill}</span>`).join("")}
      </div>
    </article>
  `).join("");
}

/* =========================================================
   SERVICES
   ========================================================= */
const SERVICES = [
  { number: "01", title: "Machine Learning", description: "End-to-end machine learning solutions including preprocessing, model training, evaluation and prediction.", tags: ["Python", "Scikit-learn", "ML"] },
  { number: "02", title: "Data Analysis", description: "Clean, explore and understand data to discover patterns, insights and useful business information.", tags: ["Pandas", "NumPy", "EDA"] },
  { number: "03", title: "ML Web Applications", description: "Transform trained models into interactive and user-friendly web applications.", tags: ["Streamlit", "Python", "UI"] },
  { number: "04", title: "FastAPI Development", description: "Build fast and reliable APIs for machine learning models and modern applications.", tags: ["FastAPI", "REST API", "Backend"] },
];

function renderServices() {
  const grid = document.getElementById("servicesGrid");
  if (!grid) return;

  grid.innerHTML = SERVICES.map((service, index) => `
    <article class="service-card reveal" style="--delay:${index * 90}ms">
      <div class="service-header">
        <span class="service-number">${service.number}</span>
        <span class="service-arrow">&#8599;</span>
      </div>
      <h3>${service.title}</h3>
      <p>${service.description}</p>
      <div class="service-tags">
        ${service.tags.map((tag) => `<span>${tag}</span>`).join("")}
      </div>
    </article>
  `).join("");
}

/* =========================================================
   TYPING EFFECT
   ========================================================= */
const TYPING_WORDS = [
  "Python Developer",
  "Machine Learning Developer",
  "Data Science Enthusiast",
  "FastAPI Developer",
  "AI & Deep Learning Enthusiast",
];

function startTypingAnimation() {
  const el = document.getElementById("typingText");
  if (!el) return;

  if (!canAnimate) {
    el.textContent = TYPING_WORDS[0];
    return;
  }

  const TYPE_SPEED = 75;
  const DELETE_SPEED = 38;
  const HOLD_MS = 1700;
  const NEXT_DELAY = 350;

  let wordIndex = 0;
  let charIndex = 0;
  let isDeleting = false;

  function tick() {
    const word = TYPING_WORDS[wordIndex];

    if (!isDeleting) {
      charIndex += 1;
      el.textContent = word.slice(0, charIndex);
      if (charIndex === word.length) {
        isDeleting = true;
        setTimeout(tick, HOLD_MS);
        return;
      }
      setTimeout(tick, TYPE_SPEED);
    } else {
      charIndex -= 1;
      el.textContent = word.slice(0, charIndex);
      if (charIndex === 0) {
        isDeleting = false;
        wordIndex = (wordIndex + 1) % TYPING_WORDS.length;
        setTimeout(tick, NEXT_DELAY);
        return;
      }
      setTimeout(tick, DELETE_SPEED);
    }
  }
  tick();
}

/* =========================================================
   SCROLL PROGRESS + NAVBAR
   ========================================================= */
const navbar = document.getElementById("navbar");

function updateScrollProgress() {
  const bar = document.getElementById("scrollProgress");
  if (!bar) return;
  const scrollable = document.documentElement.scrollHeight - window.innerHeight;
  const percent = scrollable > 0 ? (window.scrollY / scrollable) * 100 : 0;
  bar.style.width = `${percent}%`;
}

function handleNavbarScrollState() {
  if (!navbar) return;
  navbar.classList.toggle("scrolled", window.scrollY > 30);
}

/* =========================================================
   MOBILE MENU
   ========================================================= */
function setupMobileMenu() {
  const hamburger = document.getElementById("hamburger");
  const navLinks = document.getElementById("navLinks");
  if (!hamburger || !navLinks) return;

  hamburger.addEventListener("click", () => {
    const open = hamburger.classList.toggle("open");
    navLinks.classList.toggle("open", open);
    hamburger.setAttribute("aria-expanded", String(open));
    document.body.classList.toggle("menu-open", open);
  });

  navLinks.querySelectorAll("a").forEach((link) => {
    link.addEventListener("click", () => {
      hamburger.classList.remove("open");
      navLinks.classList.remove("open");
      hamburger.setAttribute("aria-expanded", "false");
      document.body.classList.remove("menu-open");
    });
  });
}

/* =========================================================
   ACTIVE NAVIGATION
   ========================================================= */
function setupActiveNavigation() {
  const sections = document.querySelectorAll("main section[id]");
  const links = document.querySelectorAll(".nav-link");
  if (!sections.length || !links.length) return;

  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        links.forEach((link) => link.classList.remove("active-link"));
        const active = document.querySelector(`.nav-link[href="#${entry.target.id}"]`);
        if (active) active.classList.add("active-link");
      });
    },
    { threshold: 0.2, rootMargin: "-25% 0px -55% 0px" }
  );

  sections.forEach((section) => observer.observe(section));
}

/* =========================================================
   REVEAL ANIMATIONS
   ========================================================= */
const revealObserver = new IntersectionObserver(
  (entries, obs) => {
    entries.forEach((entry) => {
      if (!entry.isIntersecting) return;
      entry.target.classList.add("is-visible");
      obs.unobserve(entry.target);
    });
  },
  { threshold: 0.12, rootMargin: "0px 0px -50px 0px" }
);

function observeReveal(elements) {
  elements.forEach((el) => revealObserver.observe(el));
}

function setupRevealAnimations() {
  const elements = document.querySelectorAll(
    ".reveal, .section-title, .section-sub, .about-text, .highlight-list li"
  );
  elements.forEach((el) => el.classList.add("reveal"));

  if (!canAnimate) {
    elements.forEach((el) => el.classList.add("is-visible"));
    return;
  }
  observeReveal(elements);
}

/* =========================================================
   3D CARD TILT
   ========================================================= */
function attachTilt(card) {
  if (!canAnimate) return;
  let frame = null;

  card.addEventListener("mousemove", (event) => {
    const rect = card.getBoundingClientRect();
    const x = (event.clientX - rect.left) / rect.width - 0.5;
    const y = (event.clientY - rect.top) / rect.height - 0.5;
    const rotateX = -y * 7;
    const rotateY = x * 7;

    if (frame) cancelAnimationFrame(frame);
    frame = requestAnimationFrame(() => {
      card.style.transform = `perspective(1000px) rotateX(${rotateX}deg) rotateY(${rotateY}deg) translateY(-8px)`;
    });
  });

  card.addEventListener("mouseleave", () => {
    if (frame) cancelAnimationFrame(frame);
    card.style.transform = "perspective(1000px) rotateX(0deg) rotateY(0deg) translateY(0)";
  });
}

function setupCardTilt() {
  document
    .querySelectorAll(".project-card, .service-card, .skill-category, .about-highlight-card")
    .forEach(attachTilt);
}

/* =========================================================
   MAGNETIC BUTTONS
   ========================================================= */
function setupMagneticButtons() {
  if (!canAnimate) return;
  document.querySelectorAll(".btn-magnetic").forEach((button) => {
    button.addEventListener("mousemove", (event) => {
      const rect = button.getBoundingClientRect();
      const x = event.clientX - (rect.left + rect.width / 2);
      const y = event.clientY - (rect.top + rect.height / 2);
      button.style.transform = `translate(${x * 0.12}px, ${y * 0.12}px)`;
    });
    button.addEventListener("mouseleave", () => {
      button.style.transform = "translate(0,0)";
    });
  });
}

/* =========================================================
   HERO MOUSE GLOW + IMAGE PARALLAX
   ========================================================= */
function setupMouseGlow() {
  if (!canAnimate) return;
  const hero = document.querySelector(".hero");
  if (!hero) return;

  hero.addEventListener("mousemove", (event) => {
    const rect = hero.getBoundingClientRect();
    const x = ((event.clientX - rect.left) / rect.width) * 100;
    const y = ((event.clientY - rect.top) / rect.height) * 100;
    hero.style.setProperty("--mouse-x", `${x}%`);
    hero.style.setProperty("--mouse-y", `${y}%`);
  });
}

function setupImageParallax() {
  if (!canAnimate) return;
  const image = document.getElementById("heroPhoto");
  const hero = document.querySelector(".hero");
  if (!image || !hero) return;

  hero.addEventListener("mousemove", (event) => {
    const rect = hero.getBoundingClientRect();
    const x = (event.clientX - rect.left) / rect.width - 0.5;
    const y = (event.clientY - rect.top) / rect.height - 0.5;
    image.style.transform = `scale(1.04) translate(${x * 10}px, ${y * 8}px)`;
  });

  hero.addEventListener("mouseleave", () => {
    image.style.transform = "scale(1) translate(0,0)";
  });
}

/* =========================================================
   BACK TO TOP
   ========================================================= */
function setupBackToTop() {
  const button = document.getElementById("backToTop");
  if (!button) return;

  window.addEventListener(
    "scroll",
    () => button.classList.toggle("visible", window.scrollY > 600),
    { passive: true }
  );

  button.addEventListener("click", () => {
    window.scrollTo({ top: 0, behavior: canAnimate ? "smooth" : "auto" });
  });
}

/* =========================================================
   CURRENT YEAR
   ========================================================= */
function setYear() {
  const year = document.getElementById("year");
  if (year) year.textContent = new Date().getFullYear();
}

/* =========================================================
   PROJECTS (from the FastAPI backend)
   ========================================================= */
const projectsGrid = document.getElementById("projectsGrid");
const projectsStatus = document.getElementById("projectsStatus");

function buildProjectCard(project, index) {
  const card = document.createElement("article");
  card.className = "project-card reveal";
  card.style.setProperty("--delay", `${index * 80}ms`);

  const imageWrap = document.createElement("div");
  imageWrap.className = "project-image";

  if (project.image_url) {
    const img = document.createElement("img");
    img.src = project.image_url; // validated https/http URL from the API
    img.alt = `${project.title} screenshot`;
    img.loading = "lazy";
    imageWrap.appendChild(img);
  } else {
    const placeholder = document.createElement("div");
    placeholder.className = "project-placeholder";
    const span = document.createElement("span");
    span.textContent = "ML";
    placeholder.appendChild(span);
    imageWrap.appendChild(placeholder);
  }

  const overlay = document.createElement("div");
  overlay.className = "project-overlay";
  const overlayLabel = document.createElement("span");
  overlayLabel.textContent = "VIEW PROJECT";
  const overlayArrow = document.createElement("span");
  overlayArrow.textContent = "\u2197";
  overlay.append(overlayLabel, overlayArrow);
  imageWrap.appendChild(overlay);

  const body = document.createElement("div");
  body.className = "project-content";

  const meta = document.createElement("div");
  meta.className = "project-meta";
  const metaIndex = document.createElement("span");
  metaIndex.textContent = `PROJECT ${String(index + 1).padStart(2, "0")}`;
  const metaTag = document.createElement("span");
  metaTag.textContent = "ML / AI";
  meta.append(metaIndex, metaTag);

  const title = document.createElement("h3");
  title.textContent = project.title; // textContent: safe against XSS

  const desc = document.createElement("p");
  desc.textContent = project.description;

  body.append(meta, title, desc);

  // Technology badges
  if (project.technologies && project.technologies.length) {
    const techWrap = document.createElement("div");
    techWrap.className = "project-tech";
    project.technologies.forEach((tech) => {
      const span = document.createElement("span");
      span.textContent = tech;
      techWrap.appendChild(span);
    });
    body.appendChild(techWrap);
  }

  // Action links - only shown when the admin actually provided a URL
  const actions = document.createElement("div");
  actions.className = "project-actions";

  if (project.github_url) {
    const githubLink = document.createElement("a");
    githubLink.href = project.github_url;
    githubLink.target = "_blank";
    githubLink.rel = "noopener noreferrer";
    githubLink.className = "project-link";
    githubLink.textContent = "GitHub";
    actions.appendChild(githubLink);
  }

  if (project.live_demo_url) {
    const demoLink = document.createElement("a");
    demoLink.href = project.live_demo_url;
    demoLink.target = "_blank";
    demoLink.rel = "noopener noreferrer";
    demoLink.className = "project-link project-link-primary";
    demoLink.textContent = "Live Demo";
    actions.appendChild(demoLink);
  }

  if (actions.childElementCount > 0) {
    body.appendChild(actions);
  }

  card.append(imageWrap, body);
  attachTilt(card);
  return card;
}

async function loadProjects() {
  if (!projectsGrid) return;

  try {
    const response = await fetch(`${API_BASE_URL}/api/projects`, {
      method: "GET",
      credentials: "omit",
    });

    if (!response.ok) {
      throw new Error(`Request failed with status ${response.status}`);
    }

    const projects = await response.json();

    if (!Array.isArray(projects) || projects.length === 0) {
      if (projectsStatus) projectsStatus.textContent = "Projects will be added soon.";
      return;
    }

    if (projectsStatus) projectsStatus.remove();

    const fragment = document.createDocumentFragment();
    projects.forEach((project, index) => fragment.appendChild(buildProjectCard(project, index)));
    projectsGrid.appendChild(fragment);

    // Project cards are added after the initial page render, so hand
    // them to the reveal observer separately from the static content.
    observeReveal(projectsGrid.querySelectorAll(".reveal"));
  } catch (error) {
    // Never expose internal error details to the visitor.
    if (projectsStatus) projectsStatus.textContent = "Projects are temporarily unavailable.";
  }
}

/* =========================================================
   SMOOTH ANCHOR SCROLL
   ========================================================= */
function setupSmoothScroll() {
  document.querySelectorAll('a[href^="#"]').forEach((link) => {
    link.addEventListener("click", (event) => {
      const targetId = link.getAttribute("href");
      if (!targetId || targetId === "#") return;
      const target = document.querySelector(targetId);
      if (!target) return;
      event.preventDefault();
      target.scrollIntoView({ behavior: canAnimate ? "smooth" : "auto", block: "start" });
    });
  });
}

/* =========================================================
   INITIALIZE
   ========================================================= */
document.addEventListener("DOMContentLoaded", () => {
  renderAboutHighlights();
  renderSkills();
  renderServices();

  startTypingAnimation();

  setupMobileMenu();
  setupActiveNavigation();

  setupRevealAnimations();
  setupCardTilt();

  setupMagneticButtons();
  setupMouseGlow();
  setupImageParallax();

  setupBackToTop();
  setupSmoothScroll();

  setYear();
  loadProjects();

  updateScrollProgress();
  handleNavbarScrollState();
});

window.addEventListener(
  "scroll",
  () => {
    updateScrollProgress();
    handleNavbarScrollState();
  },
  { passive: true }
);
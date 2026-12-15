/* ==========================================================================
   Mboa Avatar Studio 3D : logique d'interface locale
   - Traduction fidèle de AvatarConfig en libellés français
   - Calcul de carnation identique à core/skin.py (linéaire -> sRGB)
   - Conservation intégrale de la configuration (sous-ton, cheveux, visage)
   ========================================================================== */

(() => {
  "use strict";

  const $ = (id) => document.getElementById(id);

  const stage = $("viewport-stage");
  const viewer = $("avatar-viewer");
  const statusText = $("status-text");
  const dlGlb = $("dl-glb");
  const dlFbx = $("dl-fbx");
  const sideDlGlb = $("side-dl-glb");
  const sideDlFbx = $("side-dl-fbx");

  // Constantes exactes de core/skin.py pour un nuancier fidèle au shader Blender.
  const LIGHT_SKIN = [0.76, 0.56, 0.42];
  const DARK_SKIN = [0.06, 0.03, 0.02];
  const UNDERTONE_GAIN = [0.12, 0.0, -0.15];
  const MIN_CHANNEL = 0.01;

  const GENDER_LABELS = {
    feminine: "Féminin",
    masculine: "Masculin",
    neutral: "Neutre",
  };

  const HAIR_LABELS = {
    shaved: "Crâne rasé",
    short_fade: "Dégradé court",
    afro_short: "Afro court",
    afro_long: "Afro long",
    braids_short: "Nattes courtes",
    braids_long: "Nattes longues",
    locks_short: "Locks courtes",
    locks_long: "Locks longues",
  };

  const OUTFIT_LABELS = {
    contemporary_casual: "Casual contemporain",
    contemporary_urban: "Urbain / Costume",
    contemporary_sport: "Tenue de sport",
    traditional_boubou: "Grand boubou (gandoura)",
    traditional_pagne: "Kaba ngondo / pagne",
    traditional_sandja: "Sandja",
    traditional_toghu: "Toghu",
    traditional_obom_ceremonie: "Obom (cérémonie Fang-Beti)",
    traditional_ndop_moderne: "Ndop (imprimé moderne)",
    traditional_pagne_mayafi: "Pagne et mayafi (Grand-Nord)",
    contemporary_wax: "Wax contemporain",
    traditional_bamoun: "Boubou bamoun (tiè-yàa)",
  };

  // cheekbone_height et eye_size n'ont pas de curseur : sans effet en mode de secours tant que
  // base_humanoid.blend n'a pas ces shape keys. Leur valeur (issue de l'analyse) est conservee.
  const FACE_CONTROLS = [
    ["face-roundness", "face-roundness-val", "face_roundness"],
    ["face-jaw", "face-jaw-val", "jaw_width"],
    ["face-nose-width", "face-nose-width-val", "nose_width"],
    ["face-nose-bridge", "face-nose-bridge-val", "nose_bridge"],
    ["face-lips", "face-lips-val", "lip_fullness"],
  ];

  const ENV_PRESETS = {
    studio_clair: {
      label: "Cyclorama clair",
      tone: "light",
      exp: "1.12",
      top: "#f7f8fa",
      mid: "#e9edf2",
      bot: "#cfd6e0",
      floor: "#b7c0ce",
      sun: "rgba(255, 255, 255, 0.96)",
      grid: "rgba(23, 24, 27, 0.07)",
    },
    studio_sombre: {
      label: "Studio neutre",
      tone: "dark",
      exp: "1.18",
      top: "#1e2025",
      mid: "#2f333c",
      bot: "#1d1f24",
      floor: "#121317",
      sun: "rgba(255, 249, 238, 0.84)",
      grid: "rgba(255, 255, 255, 0.07)",
    },
    lumieres_scene: {
      label: "Lumières scène",
      tone: "dark",
      exp: "1.22",
      top: "#111b30",
      mid: "#1f3459",
      bot: "#121724",
      floor: "#0b0e16",
      sun: "rgba(223, 168, 68, 0.92)",
      grid: "rgba(223, 168, 68, 0.14)",
    },
    soleil_yaounde: {
      label: "Soleil Yaoundé",
      tone: "dark",
      exp: "1.20",
      top: "#3a2112",
      mid: "#b86b28",
      bot: "#2b1910",
      floor: "#140d09",
      sun: "rgba(252, 208, 122, 0.96)",
      grid: "rgba(252, 208, 122, 0.11)",
    },
  };

  let activeStep = 1;
  let activeMode = "prompt";
  let hasLoadedModel = false;
  let pollTimer = null;
  let presetCache = new Map();
  let currentConfig = {
    name: "Studio_Web_Avatar",
    description: "",
    gender_presentation: "feminine",
    age: 28,
    skin: { melanin: 0.55, undertone: 0.25, roughness: 0.45 },
    morphology: {
      height_scale: 1.0,
      body_weight: 0.3,
      muscularity: 0.78,
      shoulder_width: 0.42,
      hip_width: 0.62,
    },
    facial_traits: {
      face_roundness: 0.5,
      jaw_width: 0.5,
      cheekbone_height: 0.5,
      nose_width: 0.55,
      nose_bridge: 0.5,
      lip_fullness: 0.6,
      eye_size: 0.5,
    },
    hair: { style: "afro_short", color_hex: "#1A1412" },
    outfit: {
      style: "contemporary_casual",
      primary_color_hex: "#2B4C7E",
      secondary_color_hex: "#D9A441",
      accessories: [],
    },
  };

  // =========================================================================
  // Conversions colorimétriques (core/skin.py : linéaire -> sRGB)
  // =========================================================================

  function linearToSrgb(c) {
    const clamped = Math.max(0, Math.min(1, c));
    return clamped <= 0.0031308
      ? 12.92 * clamped
      : 1.055 * Math.pow(clamped, 1 / 2.4) - 0.055;
  }

  function skinCssColor(melanin, undertone) {
    const t = Math.max(0, Math.min(1, melanin));
    const channels = [0, 1, 2].map((i) => {
      const base = LIGHT_SKIN[i] + (DARK_SKIN[i] - LIGHT_SKIN[i]) * t;
      const linear = Math.max(MIN_CHANNEL, Math.min(1, base * (1 + undertone * UNDERTONE_GAIN[i])));
      return Math.round(linearToSrgb(linear) * 255);
    });
    return `rgb(${channels[0]}, ${channels[1]}, ${channels[2]})`;
  }

  function describeSkinTone(melanin, undertone) {
    let base = "Carnation ambrée";
    if (melanin < 0.28) base = "Carnation claire";
    else if (melanin < 0.48) base = "Carnation dorée";
    else if (melanin < 0.68) base = "Carnation ambrée";
    else if (melanin < 0.85) base = "Carnation foncée";
    else base = "Carnation ébène";

    let tone = "sous-ton neutre";
    if (undertone < -0.15) tone = "sous-ton froid";
    else if (undertone > 0.15) tone = "sous-ton chaud";
    return `${base}, ${tone}`;
  }

  function formatSigned(val) {
    const num = Number(val);
    const sign = num > 0 ? "+" : "";
    return `${sign}${num.toFixed(2).replace(".", ",")}`;
  }

  function formatPct(val) {
    return `${Math.round(Number(val) * 100)} %`;
  }

  function formatScale(val) {
    return `${Number(val).toFixed(2).replace(".", ",")}×`;
  }

  const PRESET_LABELS = {
    personnage_a: "Personnage A (Boissons)",
    personnage_b: "Personnage B (Traditionnel)",
    personnage_c: "Personnage C (Urbain)",
    preset_04_mama_marche: "04. Mama marché",
    preset_05_musicien_locks: "05. Musicien locks",
    preset_06_grand_mere_sagesse: "06. Grand-mère sagesse",
    preset_07_sprinter_sport: "07. Sprinter sport",
    preset_08_etudiante_afro_long: "08. Étudiante afro long",
    preset_09_ingenieur_locks_courtes: "09. Ingénieur locks courtes",
    preset_10_cheffe_entreprise: "10. Cheffe d'entreprise",
    preset_11_ado_lyceen: "11. Ado lycéen",
    preset_12_danseuse_sport: "12. Danseuse sport",
  };

  function formatPresetStem(stem) {
    if (PRESET_LABELS[stem]) return PRESET_LABELS[stem];
    const cleaned = stem
      .replace(/^preset_(\d+)_/i, "$1. ")
      .replaceAll("_", " ")
      .replace(/\b([a-z])$/i, (m) => m.toUpperCase());
    return cleaned.charAt(0).toUpperCase() + cleaned.slice(1);
  }

  function formatCharacterSummary(cfg) {
    const age = cfg.age;
    let subject = "Personnage";
    if (age <= 2) {
      subject = "Bébé";
    } else if (age <= 12) {
      subject = cfg.gender_presentation === "feminine" ? "Fille" : cfg.gender_presentation === "masculine" ? "Garçon" : "Enfant";
    } else if (age <= 17) {
      subject = cfg.gender_presentation === "feminine" ? "Adolescente" : cfg.gender_presentation === "masculine" ? "Adolescent" : "Adolescent";
    } else if (cfg.gender_presentation === "feminine") {
      subject = "Femme";
    } else if (cfg.gender_presentation === "masculine") {
      subject = "Homme";
    }

    const hair = (HAIR_LABELS[cfg.hair.style] || cfg.hair.style).toLowerCase();
    const outfit = (OUTFIT_LABELS[cfg.outfit.style] || cfg.outfit.style).toLowerCase();
    return `${subject} de ${age} ans, ${hair}, ${outfit}`;
  }

  // =========================================================================
  // Mise à jour visuelle du nuancier, des libellés et de la plaque scène
  // =========================================================================

  function updateSkinCalibrator(melanin, undertone) {
    const cssColor = skinCssColor(melanin, undertone);
    $("skin-orb").style.backgroundColor = cssColor;
    $("an-skin-dot").style.backgroundColor = cssColor;
    $("plate-skin-dot").style.backgroundColor = cssColor;

    $("skin-tone-name").textContent = describeSkinTone(melanin, undertone);
    $("skin-tone-metrics").textContent = `Mélanine ${formatPct(melanin)}, sous-ton ${formatSigned(undertone)}`;
    $("skin-marker").style.left = `${Math.max(2, Math.min(98, melanin * 100))}%`;

    const stops = [0, 0.15, 0.3, 0.45, 0.6, 0.75, 0.88, 1].map(
      (t) => `${skinCssColor(t, undertone)} ${Math.round(t * 100)}%`
    );
    $("skin-spectrum").style.background = `linear-gradient(90deg, ${stops.join(", ")})`;
  }

  function highlightOutfitSwatch(hex) {
    const upper = (hex || "").toUpperCase();
    document.querySelectorAll("#outfit-palette .palette-swatch").forEach((btn) => {
      btn.classList.toggle("is-selected", (btn.dataset.color || "").toUpperCase() === upper);
    });
  }

  function syncReadoutsFromConfig(cfg) {
    $("an-gender").textContent = GENDER_LABELS[cfg.gender_presentation] || cfg.gender_presentation;
    $("an-age").textContent = `${cfg.age} ans`;
    $("an-hair").textContent = HAIR_LABELS[cfg.hair.style] || cfg.hair.style;
    $("an-outfit").textContent = OUTFIT_LABELS[cfg.outfit.style] || cfg.outfit.style;
    $("an-skin").textContent = formatPct(cfg.skin.melanin);
    $("an-morph").textContent = `Poids ${formatPct(cfg.morphology.body_weight)}, muscle ${formatPct(cfg.morphology.muscularity)}`;

    updateSkinCalibrator(cfg.skin.melanin, cfg.skin.undertone);

    if (!hasLoadedModel) {
      $("viewer-title").textContent = cfg.name || "Studio_Web_Avatar";
      $("viewer-meta").textContent = formatCharacterSummary(cfg);
    }
  }

  function applyConfigToForm(cfg) {
    currentConfig = structuredClone(cfg);

    $("avatar-name").value = cfg.name || "Studio_Web_Avatar";
    $("desc-input").value = cfg.description || "";
    $("gender-select").value = cfg.gender_presentation;

    $("age-range").value = cfg.age;
    $("age-val").textContent = `${cfg.age} ans`;

    $("height-range").value = cfg.morphology.height_scale;
    $("height-val").textContent = formatScale(cfg.morphology.height_scale);

    $("weight-range").value = cfg.morphology.body_weight;
    $("weight-val").textContent = formatPct(cfg.morphology.body_weight);

    $("muscle-range").value = cfg.morphology.muscularity;
    $("muscle-val").textContent = formatPct(cfg.morphology.muscularity);

    $("melanin-range").value = cfg.skin.melanin;
    $("melanin-val").textContent = formatPct(cfg.skin.melanin);

    $("undertone-range").value = cfg.skin.undertone;
    $("undertone-val").textContent = formatSigned(cfg.skin.undertone);

    const traits = cfg.facial_traits || {};
    FACE_CONTROLS.forEach(([inputId, valId, key]) => {
      const value = traits[key] ?? 0.5;
      $(inputId).value = value;
      $(valId).textContent = formatPct(value);
    });

    $("hair-select").value = cfg.hair.style;

    $("outfit-select").value = cfg.outfit.style;
    applyOutfitColors(cfg.outfit.primary_color_hex || "#2B4C7E",
                      cfg.outfit.secondary_color_hex || "#D9A441");

    syncReadoutsFromConfig(currentConfig);
  }

  let outfitDefaults = {};

  function applyOutfitColors(primary, secondary) {
    const outfitHex = primary.toUpperCase();
    $("outfit-color").value = outfitHex;
    $("outfit-color-hex").textContent = outfitHex;
    $("outfit-secondary-color").value = secondary.toUpperCase();
    $("outfit-secondary-hex").textContent = secondary.toUpperCase();
    highlightOutfitSwatch(outfitHex);
  }

  function collectConfigFromForm() {
    const gender = $("gender-select").value;
    const genderChanged = gender !== currentConfig.gender_presentation;
    const facialTraits = { ...(currentConfig.facial_traits || {}) };
    FACE_CONTROLS.forEach(([inputId, , key]) => {
      facialTraits[key] = parseFloat($(inputId).value);
    });

    const nextConfig = {
      name: $("avatar-name").value.trim() || "Studio_Web_Avatar",
      description: $("desc-input").value.trim(),
      gender_presentation: gender,
      age: parseInt($("age-range").value, 10),
      skin: {
        melanin: parseFloat($("melanin-range").value),
        undertone: parseFloat($("undertone-range").value),
        roughness: currentConfig.skin?.roughness ?? 0.45,
      },
      morphology: {
        height_scale: parseFloat($("height-range").value),
        body_weight: parseFloat($("weight-range").value),
        muscularity: parseFloat($("muscle-range").value),
        shoulder_width: genderChanged
          ? (gender === "masculine" ? 0.6 : gender === "feminine" ? 0.42 : 0.5)
          : (currentConfig.morphology?.shoulder_width ?? 0.5),
        hip_width: genderChanged
          ? (gender === "masculine" ? 0.42 : gender === "feminine" ? 0.62 : 0.5)
          : (currentConfig.morphology?.hip_width ?? 0.5),
      },
      facial_traits: facialTraits,
      hair: {
        style: $("hair-select").value,
        // Pas de selecteur : la couleur n'est appliquee qu'en mode MPFB. On garde celle de l'analyse.
        color_hex: currentConfig.hair?.color_hex || "#1A1412",
      },
      outfit: {
        style: $("outfit-select").value,
        primary_color_hex: $("outfit-color").value.toUpperCase(),
        secondary_color_hex: $("outfit-secondary-color").value.toUpperCase(),
        accessories: [...(currentConfig.outfit?.accessories || [])],
      },
    };

    currentConfig = nextConfig;
    return nextConfig;
  }

  // =========================================================================
  // Navigation entre étapes et modes
  // =========================================================================

  function goStep(stepNum) {
    activeStep = stepNum;
    [1, 2, 3].forEach((n) => {
      const tab = $(`tab-${n}`);
      const panel = $(`panel-${n}`);
      const footer = $(`footer-${n}`);
      const isActive = n === stepNum;
      tab.setAttribute("aria-selected", String(isActive));
      panel.classList.toggle("is-active", isActive);
      footer.classList.toggle("is-active", isActive);
    });
  }

  function switchMode(mode) {
    activeMode = mode;
    const isPrompt = mode === "prompt";
    $("seg-prompt").setAttribute("aria-pressed", String(isPrompt));
    $("seg-preset").setAttribute("aria-pressed", String(!isPrompt));
    $("mode-prompt").hidden = !isPrompt;
    $("mode-preset").hidden = isPrompt;

    const footer1 = $("footer-1");
    $("btn-analyze").hidden = !isPrompt;
    footer1.classList.toggle("is-single", !isPrompt);
    $("btn-step1-next").textContent = isPrompt ? "Ajuster le profil" : "Charger ce preset";

    if (!isPrompt && $("preset-select").value) {
      previewSelectedPreset($("preset-select").value);
    }
  }

  function showError(elementId, title, detail) {
    const el = $(elementId);
    el.innerHTML = "";
    const heading = document.createElement("strong");
    heading.textContent = title;
    const body = document.createElement("span");
    body.textContent = detail;
    el.append(heading, body);
    el.classList.add("is-visible");
  }

  function clearError(elementId) {
    const el = $(elementId);
    el.classList.remove("is-visible");
    el.textContent = "";
  }

  // =========================================================================
  // Scène 3D : environnements panoramiques, caméra et animations 4D
  // =========================================================================

  function buildPanoramaDataUrl(cfg) {
    const canvas = document.createElement("canvas");
    canvas.width = 1024;
    canvas.height = 512;
    const ctx = canvas.getContext("2d");

    const grad = ctx.createLinearGradient(0, 0, 0, 512);
    grad.addColorStop(0.0, cfg.top);
    grad.addColorStop(0.5, cfg.mid);
    grad.addColorStop(0.52, cfg.bot);
    grad.addColorStop(1.0, cfg.floor);
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, 1024, 512);

    const halo = ctx.createRadialGradient(720, 168, 16, 720, 168, 240);
    halo.addColorStop(0, cfg.sun);
    halo.addColorStop(1, "rgba(0, 0, 0, 0)");
    ctx.fillStyle = halo;
    ctx.fillRect(0, 0, 1024, 512);

    if (cfg.grid) {
      ctx.strokeStyle = cfg.grid;
      ctx.lineWidth = 1;
      for (let y = 266; y < 512; y += 24) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(1024, y);
        ctx.stroke();
      }
      for (let x = 0; x < 1024; x += 48) {
        ctx.beginPath();
        ctx.moveTo(x, 266);
        ctx.lineTo(x, 512);
        ctx.stroke();
      }
    }
    return canvas.toDataURL("image/png");
  }

  function setEnvironment(key, announce = true) {
    const cfg = ENV_PRESETS[key] || ENV_PRESETS.studio_clair;
    const pano = buildPanoramaDataUrl(cfg);
    stage.dataset.stageTone = cfg.tone;
    viewer.exposure = cfg.exp;
    viewer.environmentImage = pano;
    viewer.skyboxImage = pano;

    document.querySelectorAll("[data-env]").forEach((btn) => {
      btn.classList.toggle("is-active", btn.dataset.env === key);
    });

    if (announce) {
      statusText.textContent = `Éclairage activé : ${cfg.label}.`;
    }
  }

  function setAnimation(prefix, activeBtn) {
    document.querySelectorAll("[data-anim]").forEach((btn) => {
      btn.classList.toggle("is-active", btn === activeBtn);
    });
    if (!hasLoadedModel) {
      statusText.textContent = "Générez d'abord un avatar pour lire l'animation 4D.";
      return;
    }
    const list = viewer.availableAnimations || [];
    const match = list.find((a) => a.startsWith(prefix));
    if (match) {
      viewer.animationName = match;
      viewer.play();
      $("anim-play").textContent = "Pause";
      $("anim-play").classList.remove("is-active");
      statusText.textContent = `Animation 4D active : ${activeBtn.textContent}.`;
    } else {
      statusText.textContent = `Animation '${activeBtn.textContent}' absente de ce modèle.`;
    }
  }

  function togglePlay() {
    const btn = $("anim-play");
    if (!hasLoadedModel) {
      statusText.textContent = "Générez d'abord un avatar pour contrôler la lecture 4D.";
      return;
    }
    if (viewer.paused) {
      viewer.play();
      btn.textContent = "Pause";
      btn.classList.remove("is-active");
      statusText.textContent = "Lecture de l'animation reprise.";
    } else {
      viewer.pause();
      btn.textContent = "Lecture";
      btn.classList.add("is-active");
      statusText.textContent = "Animation mise en pause.";
    }
  }

  function setCamera(orbit, activeBtn) {
    viewer.cameraOrbit = orbit;
    viewer.cameraTarget = "0m 0.92m 0m";
    document.querySelectorAll("[data-orbit]").forEach((btn) => {
      btn.classList.toggle("is-active", btn === activeBtn);
    });
  }

  function toggleRotate() {
    viewer.autoRotate = !viewer.autoRotate;
    $("cam-rot").classList.toggle("is-active", viewer.autoRotate);
  }

  // =========================================================================
  // API locale : presets, analyse NLP, génération et téléchargement
  // =========================================================================

  async function fetchPreset(name) {
    if (presetCache.has(name)) {
      return presetCache.get(name);
    }
    const res = await fetch(`/api/preset?name=${encodeURIComponent(name)}`);
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.error || `Impossible de charger le preset '${name}'.`);
    }
    presetCache.set(name, data);
    return data;
  }

  async function previewSelectedPreset(name) {
    try {
      const cfg = await fetchPreset(name);
      $("preset-preview-name").textContent = `${cfg.name} (${cfg.age} ans)`;
      $("preset-preview-desc").textContent = cfg.description || formatCharacterSummary(cfg);
      $("preset-skin-dot").style.backgroundColor = skinCssColor(cfg.skin.melanin, cfg.skin.undertone);
      $("preset-outfit-dot").style.backgroundColor = cfg.outfit.primary_color_hex || "#2B4C7E";
    } catch (err) {
      $("preset-preview-name").textContent = "Preset indisponible";
      $("preset-preview-desc").textContent = err.message;
    }
  }

  async function loadPresets() {
    try {
      const res = await fetch("/api/presets");
      const data = await res.json();
      const select = $("preset-select");
      select.innerHTML = "";
      const list = data.presets || [];
      list.forEach((stem) => {
        const opt = document.createElement("option");
        opt.value = stem;
        opt.textContent = formatPresetStem(stem);
        select.appendChild(opt);
      });
      if (list.length > 0) {
        await previewSelectedPreset(list[0]);
      }
      return list.length;
    } catch {
      statusText.textContent = "Impossible de récupérer la liste des presets locaux.";
      return 0;
    }
  }

  async function loadSelectedPresetAndAdvance() {
    const name = $("preset-select").value;
    if (!name) return;
    try {
      clearError("analysis-error");
      // Toujours le preset affiché dans la liste : l'aperçu en arrière-plan peut être
      // encore en cours ou avoir échoué. Le cache rend cet appel instantané si déjà chargé.
      const cfg = await fetchPreset(name);
      applyConfigToForm(cfg);
      $("tab-1").classList.add("is-done");
      setAnalysisStatus("is-done", "Preset chargé");
      statusText.textContent = `Preset « ${cfg.name} » chargé dans l'atelier.`;
      goStep(2);
    } catch (err) {
      showError("analysis-error", "Chargement du preset impossible", err.message);
      statusText.textContent = err.message;
    }
  }

  function setAnalysisStatus(stateClass, text, withSpinner = false) {
    const pill = $("analysis-status");
    pill.className = "status-pill";
    if (stateClass) pill.classList.add(stateClass);
    pill.innerHTML = "";
    if (withSpinner) {
      const sp = document.createElement("span");
      sp.className = "spinner";
      pill.appendChild(sp);
    }
    const label = document.createElement("span");
    label.textContent = text;
    pill.appendChild(label);
  }

  async function analyzeText(showFeedback = true) {
    const desc = $("desc-input").value.trim();
    const btn = $("btn-analyze");
    btn.disabled = true;
    clearError("analysis-error");

    if (showFeedback) {
      setAnalysisStatus("is-running", "Analyse en cours...", true);
    }

    try {
      const res = await fetch("/api/parse", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          description: desc,
          name: $("avatar-name").value.trim() || "Studio_Web_Avatar",
        }),
      });
      const cfg = await res.json();
      if (!res.ok) {
        const msg = cfg.error || `Erreur serveur (${res.status}).`;
        setAnalysisStatus("is-error", "Erreur");
        showError("analysis-error", "Analyse refusée", msg);
        statusText.textContent = `Analyse impossible : ${msg}`;
        return null;
      }

      applyConfigToForm(cfg);
      $("tab-1").classList.add("is-done");
      setAnalysisStatus("is-done", "Terminée");
      if (showFeedback) {
        statusText.textContent = `Profil extrait : ${formatCharacterSummary(cfg)}.`;
      }
      return cfg;
    } catch {
      const msg = "Le serveur local ne répond pas. Vérifiez que web_app/server.py est actif.";
      setAnalysisStatus("is-error", "Hors ligne");
      showError("analysis-error", "Connexion locale interrompue", msg);
      statusText.textContent = msg;
      return null;
    } finally {
      btn.disabled = false;
    }
  }

  function renderProgress(job) {
    const pct = Math.max(0, Math.min(100, Number(job.progress || 0)));
    $("gen-pct").textContent = `${pct} %`;
    $("gen-progress").setAttribute("aria-valuenow", String(pct));

    const bar = $("gen-bar");
    bar.style.width = `${pct}%`;
    bar.classList.toggle("is-done", job.status === "done");
    bar.classList.toggle("is-error", job.status === "error");

    $("gen-title").textContent =
      job.status === "done"
        ? "Avatar prêt pour l'export"
        : job.status === "error"
          ? "La génération a échoué"
          : "Génération Blender en cours...";

    (job.steps || []).forEach((step, idx) => {
      const row = $(`chk-${idx}`);
      if (!row) return;
      row.classList.remove("is-done", "is-running");
      const badge = row.querySelector(".pipeline-badge");
      if (step.state === "done") {
        row.classList.add("is-done");
        badge.textContent = "✓";
      } else if (step.state === "in_progress") {
        row.classList.add("is-running");
        badge.innerHTML = `<span class="spinner" aria-hidden="true"></span>`;
      } else {
        badge.textContent = String(idx + 1);
      }
    });
  }

  function setDownloadsEnabled(enabled, glbUrl = "", fbxUrl = "", avatarName = "Avatar") {
    [dlGlb, sideDlGlb].forEach((btn) => {
      btn.disabled = !enabled;
      btn.onclick = enabled ? () => downloadFile(glbUrl, `${avatarName}.glb`) : null;
    });
    [dlFbx, sideDlFbx].forEach((btn) => {
      btn.disabled = !enabled;
      btn.onclick = enabled ? () => downloadFile(fbxUrl, `${avatarName}.fbx`) : null;
    });
  }

  async function downloadFile(url, filename) {
    statusText.textContent = `Téléchargement de ${filename}...`;
    try {
      const res = await fetch(url);
      if (!res.ok) {
        statusText.textContent = `Échec du téléchargement (${res.status}).`;
        return;
      }
      const blob = await res.blob();
      const blobUrl = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = blobUrl;
      link.download = filename;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(blobUrl);
      statusText.textContent = `${filename} téléchargé (${Math.round(blob.size / 1024)} Ko).`;
    } catch {
      statusText.textContent = `Erreur réseau pendant le téléchargement de ${filename}.`;
    }
  }

  async function startGeneration() {
    if (pollTimer) {
      clearInterval(pollTimer);
      pollTimer = null;
    }

    const cfg = collectConfigFromForm();
    goStep(3);
    $("tab-2").classList.add("is-done");
    clearError("gen-error");
    setDownloadsEnabled(false);
    $("btn-generate").disabled = true;
    $("btn-regenerate").disabled = true;
    $("export-meta").textContent = "Production des fichiers .glb et .fbx en cours dans Blender 4.x...";

    renderProgress({
      progress: 5,
      status: "running",
      steps: [
        { state: "in_progress" },
        { state: "pending" },
        { state: "pending" },
        { state: "pending" },
        { state: "pending" },
      ],
    });
    statusText.textContent = `Génération 3D de « ${cfg.name} » en cours...`;

    let jobId = null;
    try {
      const res = await fetch("/api/jobs", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(cfg),
      });
      const payload = await res.json();
      if (!res.ok || !payload.job_id) {
        throw new Error(payload.error || "Impossible de démarrer la tâche Blender.");
      }
      jobId = payload.job_id;
    } catch (err) {
      renderProgress({ progress: 0, status: "error", steps: [] });
      showError("gen-error", "Démarrage impossible", err.message);
      statusText.textContent = err.message;
      $("btn-generate").disabled = false;
      $("btn-regenerate").disabled = false;
      return;
    }

    pollTimer = setInterval(async () => {
      try {
        const res = await fetch(`/api/job?id=${encodeURIComponent(jobId)}`);
        const job = await res.json();
        if (!res.ok) {
          // Ex. 404 "Job introuvable" apres un redemarrage du serveur : on arrete le suivi
          // au lieu d'interroger le serveur indefiniment.
          clearInterval(pollTimer);
          pollTimer = null;
          $("btn-generate").disabled = false;
          $("btn-regenerate").disabled = false;
          renderProgress({ progress: 0, status: "error", steps: [] });
          const detail = job.error || `Erreur serveur (${res.status}).`;
          showError("gen-error", "Suivi de la génération perdu", `${detail} Relancez la génération.`);
          statusText.textContent = detail;
          return;
        }
        renderProgress(job);

        if (job.status === "done") {
          clearInterval(pollTimer);
          pollTimer = null;
          $("tab-3").classList.add("is-done");
          $("btn-generate").disabled = false;
          $("btn-regenerate").disabled = false;

          hasLoadedModel = true;
          viewer.src = `${job.glb_url}?t=${Date.now()}`;
          stage.classList.add("has-model");
          $("viewer-title").textContent = cfg.name;
          $("viewer-meta").textContent = `${formatCharacterSummary(cfg)} (généré en ${String(job.elapsed_s).replace(".", ",")} s)`;
          $("export-meta").textContent = `Fichiers prêts pour « ${cfg.name} » (${String(job.elapsed_s).replace(".", ",")} s). Rig compatible Mixamo inclus dans le FBX.`;
          setDownloadsEnabled(true, job.glb_url, job.fbx_url, cfg.name);
          statusText.textContent = `Avatar « ${cfg.name} » prêt en ${String(job.elapsed_s).replace(".", ",")} s.`;
        } else if (job.status === "error") {
          clearInterval(pollTimer);
          pollTimer = null;
          $("btn-generate").disabled = false;
          $("btn-regenerate").disabled = false;
          const detail = job.error || "Erreur inconnue renvoyée par Blender.";
          showError(
            "gen-error",
            "Échec du pipeline Blender",
            `${detail} Vérifiez l'installation de Blender 4.x ou BLENDER_PATH puis réessayez.`
          );
          $("export-meta").textContent = "Corrigez l'erreur ci-dessus puis relancez la génération.";
          statusText.textContent = `Erreur Blender : ${detail}`;
        }
      } catch {
        clearInterval(pollTimer);
        pollTimer = null;
        $("btn-generate").disabled = false;
        $("btn-regenerate").disabled = false;
        showError("gen-error", "Suivi interrompu", "La connexion avec le serveur local a été perdue.");
      }
    }, 400);
  }

  // =========================================================================
  // Liaison des événements DOM
  // =========================================================================

  function bindEvents() {
    document.querySelectorAll(".step-tab").forEach((tab) => {
      tab.addEventListener("click", () => goStep(Number(tab.dataset.step)));
      tab.addEventListener("keydown", (event) => {
        if (event.key === "ArrowRight") {
          event.preventDefault();
          const next = activeStep === 3 ? 1 : activeStep + 1;
          goStep(next);
          $(`tab-${next}`).focus();
        } else if (event.key === "ArrowLeft") {
          event.preventDefault();
          const prev = activeStep === 1 ? 3 : activeStep - 1;
          goStep(prev);
          $(`tab-${prev}`).focus();
        }
      });
    });

    document.querySelectorAll("[data-mode]").forEach((btn) => {
      btn.addEventListener("click", () => switchMode(btn.dataset.mode));
    });

    document.querySelectorAll("[data-sample]").forEach((pill) => {
      pill.addEventListener("click", () => {
        $("desc-input").value = pill.dataset.sample;
        analyzeText(true);
      });
    });

    $("desc-input").addEventListener("keydown", (event) => {
      if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
        event.preventDefault();
        analyzeText(true);
      }
    });

    $("preset-select").addEventListener("change", (event) => {
      previewSelectedPreset(event.target.value);
    });

    $("btn-analyze").addEventListener("click", () => analyzeText(true));

    $("btn-step1-next").addEventListener("click", async () => {
      if (activeMode === "preset") {
        await loadSelectedPresetAndAdvance();
        return;
      }
      const cfg = await analyzeText(true);
      if (cfg) {
        goStep(2);
      }
    });

    $("btn-step2-back").addEventListener("click", () => goStep(1));
    $("btn-generate").addEventListener("click", () => startGeneration());
    $("btn-step3-new").addEventListener("click", () => goStep(2));
    $("btn-regenerate").addEventListener("click", () => startGeneration());

    $("btn-empty-generate").addEventListener("click", () => startGeneration());
    $("btn-empty-presets").addEventListener("click", () => {
      goStep(1);
      switchMode("preset");
    });

    // Mise à jour en direct des curseurs principaux
    const liveSync = () => syncReadoutsFromConfig(collectConfigFromForm());
    const resetOutfitColors = () => {
      const defaults = outfitDefaults[$("outfit-select").value]?.[$("gender-select").value];
      if (defaults) applyOutfitColors(...defaults);
      liveSync();
    };

    $("avatar-name").addEventListener("input", liveSync);
    $("gender-select").addEventListener("change", resetOutfitColors);
    $("hair-select").addEventListener("change", liveSync);
    $("outfit-select").addEventListener("change", resetOutfitColors);

    $("melanin-range").addEventListener("input", () => {
      $("melanin-val").textContent = formatPct($("melanin-range").value);
      liveSync();
    });
    $("undertone-range").addEventListener("input", () => {
      $("undertone-val").textContent = formatSigned($("undertone-range").value);
      liveSync();
    });
    $("age-range").addEventListener("input", () => {
      $("age-val").textContent = `${$("age-range").value} ans`;
      liveSync();
    });
    $("height-range").addEventListener("input", () => {
      $("height-val").textContent = formatScale($("height-range").value);
      liveSync();
    });
    $("weight-range").addEventListener("input", () => {
      $("weight-val").textContent = formatPct($("weight-range").value);
      liveSync();
    });
    $("muscle-range").addEventListener("input", () => {
      $("muscle-val").textContent = formatPct($("muscle-range").value);
      liveSync();
    });

    FACE_CONTROLS.forEach(([inputId, valId]) => {
      $(inputId).addEventListener("input", () => {
        $(valId).textContent = formatPct($(inputId).value);
        collectConfigFromForm();
      });
    });

    $("outfit-color").addEventListener("input", () => {
      const hex = $("outfit-color").value.toUpperCase();
      $("outfit-color-hex").textContent = hex;
      highlightOutfitSwatch(hex);
      collectConfigFromForm();
    });
    $("outfit-secondary-color").addEventListener("input", () => {
      $("outfit-secondary-hex").textContent = $("outfit-secondary-color").value.toUpperCase();
      collectConfigFromForm();
    });

    document.querySelectorAll("#outfit-palette .palette-swatch").forEach((swatch) => {
      swatch.addEventListener("click", () => {
        const hex = swatch.dataset.color.toUpperCase();
        $("outfit-color").value = hex;
        $("outfit-color-hex").textContent = hex;
        highlightOutfitSwatch(hex);
        collectConfigFromForm();
      });
    });

    // Contrôles de scène 3D
    document.querySelectorAll("[data-env]").forEach((btn) => {
      btn.addEventListener("click", () => setEnvironment(btn.dataset.env, true));
    });

    document.querySelectorAll("[data-anim]").forEach((btn) => {
      btn.addEventListener("click", () => setAnimation(btn.dataset.anim, btn));
    });

    $("anim-play").addEventListener("click", togglePlay);

    document.querySelectorAll("[data-orbit]").forEach((btn) => {
      btn.addEventListener("click", () => setCamera(btn.dataset.orbit, btn));
    });

    $("cam-rot").addEventListener("click", toggleRotate);

    viewer.addEventListener("load", () => {
      const list = viewer.availableAnimations || [];
      // Les boutons 4D n'apparaissent que si l'avatar contient des animations
      // (mode MPFB) ; en mode de secours le GLB n'en a aucune.
      const hasAnimations = list.length > 0;
      $("dock-anim").hidden = !hasAnimations;
      $("dock-anim-divider").hidden = !hasAnimations;
      const idle = list.find((a) => a.startsWith("Respiration_Studio"));
      if (idle) {
        viewer.animationName = idle;
        viewer.play();
      }
    });
  }

  // =========================================================================
  // Initialisation au chargement de la page
  // =========================================================================

  async function init() {
    bindEvents();
    try {
      const response = await fetch("/api/outfit-colors");
      if (response.ok) outfitDefaults = await response.json();
    } catch (error) {
      console.warn("Palette textile indisponible.", error);
    }
    setEnvironment("studio_clair", false);
    const presetCount = await loadPresets();
    const cfg = await analyzeText(false);
    if (cfg) {
      statusText.textContent = `Prêt : ${presetCount} presets chargés, éclairage Cyclorama clair actif.`;
    }
  }

  init();
})();

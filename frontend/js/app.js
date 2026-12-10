(function () {
  "use strict";

  // ---------- Config ----------
  // Un único usuario. Sin login. Sesión persistente en localStorage.
  // Solo se habla con svc-agent (FormData).
  const AGENT_API_BASE = "http://localhost:8000";
  const QUERY_URL = `${AGENT_API_BASE}/agent/query`;

  const STORAGE_KEY = "kora_nutritional_context";
  const SESSION_ID_KEY = "kora_session_id";
  const CHAT_HISTORY_KEY = "kora_chat_history";

  const DEFAULT_IMAGE_MESSAGE =
    "Analiza los alimentos visibles en esta fotografía e identifica qué contiene.";

  // ---------- DOM ----------
  const form = document.getElementById("queryForm");
  const btnSubmit = document.getElementById("btnSubmit");
  const btnRetry = document.getElementById("btnRetry");
  const btnNewChat = document.getElementById("btnNewChat");
  const sessionBadge = document.getElementById("sessionBadge");
  const apiBaseLabel = document.getElementById("apiBaseLabel");
  const messageInput = document.getElementById("message");

  const stateEmpty = document.getElementById("stateEmpty");
  const stateLoading = document.getElementById("stateLoading");
  const stateError = document.getElementById("stateError");
  const messagesList = document.getElementById("messagesList");
  const errorMessage = document.getElementById("errorMessage");
  const chatContainer = document.getElementById("chatContainer");
  const recentChats = document.getElementById("recentChats");

  if (apiBaseLabel) {
    apiBaseLabel.textContent = AGENT_API_BASE;
  }

  // ---------- State ----------
  // Un único session_id persistente: se crea una vez y se reutiliza siempre.
  let currentSessionId = getOrCreateSessionId();
  let lastPayload = null;
  let lastImage = null;
  /** @type {{ role: string, content: string, imageDataUrl?: string|null, visionResult?: object|null }[]} */
  let conversation = [];

  // ---------- Session (única y persistente) ----------
  function getOrCreateSessionId() {
    try {
      let id = localStorage.getItem(SESSION_ID_KEY);
      if (id && id.trim()) return id.trim();
      id =
        typeof crypto !== "undefined" && crypto.randomUUID
          ? crypto.randomUUID()
          : "kora-" + Date.now().toString(36) + "-" + Math.random().toString(36).slice(2, 10);
      localStorage.setItem(SESSION_ID_KEY, id);
      return id;
    } catch (_) {
      return "kora-fallback-session";
    }
  }

  function updateSessionUI() {
    if (!sessionBadge) return;
    if (currentSessionId) {
      const short = currentSessionId.slice(0, 8) + "…";
      sessionBadge.textContent = short;
      sessionBadge.title = currentSessionId;
    } else {
      sessionBadge.textContent = "Sin sesión";
      sessionBadge.title = "";
    }
  }

  // ---------- Helpers ----------
  function parseList(value) {
    if (!value || !value.trim()) return [];
    return value
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
  }

  function numOrNull(value) {
    if (value === "" || value === null || value === undefined) return null;
    const n = Number(value);
    return Number.isFinite(n) && n > 0 ? n : null;
  }

  function numOrZero(value) {
    if (value === "" || value === null || value === undefined) return null;
    const n = Number(value);
    return Number.isFinite(n) && n >= 0 ? n : null;
  }

  function loadContextFromStorage() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return;
      const data = JSON.parse(raw);
      Object.keys(data).forEach((id) => {
        const el = document.getElementById(id);
        if (el) el.value = data[id] ?? "";
      });
    } catch (_) {}
  }

  function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
  }

  /**
   * Construye el objeto NutritionalContext exacto del backend:
   * {
   *   user_profile, goals, current_consumption, remaining_nutrients,
   *   food_preferences, food_restrictions
   * }
   * Se serializa a JSON string y se envía en el Form field nutritional_context.
   */
  function buildNutritionalContext() {
    loadContextFromStorage();

    // --- user_profile ---
    const age = numOrNull(document.getElementById("age")?.value);
    const sex = document.getElementById("sex")?.value || null;
    const weightKg = numOrNull(document.getElementById("weightKg")?.value);
    const heightCm = numOrNull(document.getElementById("heightCm")?.value);
    const activityLevel = document.getElementById("activityLevel")?.value || null;

    let user_profile = null;
    if (
      age !== null ||
      sex ||
      weightKg !== null ||
      heightCm !== null ||
      activityLevel
    ) {
      user_profile = {
        age: age,
        sex: sex || null,
        weight_kg: weightKg,
        height_cm: heightCm,
        activity_level: activityLevel || null,
      };
      // Quitar claves null para no enviar basura innecesaria (opcional pero limpio)
      Object.keys(user_profile).forEach((k) => {
        if (user_profile[k] === null) delete user_profile[k];
      });
      if (Object.keys(user_profile).length === 0) user_profile = null;
    }

    // --- goals ---
    const primaryGoal = document.getElementById("goalPrimary")?.value || null;
    const calorieTarget = numOrNull(document.getElementById("calorieTarget")?.value);
    const proteinTarget = numOrNull(document.getElementById("proteinTarget")?.value);
    const fatsTarget = numOrNull(document.getElementById("fatsTarget")?.value);
    const carbsTarget = numOrNull(document.getElementById("carbsTarget")?.value);

    let goals = null;
    if (
      primaryGoal ||
      calorieTarget !== null ||
      proteinTarget !== null ||
      fatsTarget !== null ||
      carbsTarget !== null
    ) {
      goals = {
        primary_goal: primaryGoal || null,
        calorie_target_kcal: calorieTarget,
        protein_target_g: proteinTarget,
        fats_target_g: fatsTarget,
        carbohydrates_target_g: carbsTarget,
      };
      Object.keys(goals).forEach((k) => {
        if (goals[k] === null) delete goals[k];
      });
      if (Object.keys(goals).length === 0) goals = null;
    }

    // --- current_consumption ---
    const caloriesConsumed = numOrZero(document.getElementById("caloriesConsumed")?.value);
    const proteinConsumed = numOrZero(document.getElementById("proteinConsumed")?.value);
    const fatsConsumed = numOrZero(document.getElementById("fatsConsumed")?.value);
    const carbsConsumed = numOrZero(document.getElementById("carbsConsumed")?.value);

    let current_consumption = null;
    if (
      caloriesConsumed !== null ||
      proteinConsumed !== null ||
      fatsConsumed !== null ||
      carbsConsumed !== null
    ) {
      current_consumption = {
        calories_kcal: caloriesConsumed,
        protein_g: proteinConsumed,
        fats_g: fatsConsumed,
        carbohydrates_g: carbsConsumed,
      };
      Object.keys(current_consumption).forEach((k) => {
        if (current_consumption[k] === null) delete current_consumption[k];
      });
      if (Object.keys(current_consumption).length === 0) current_consumption = null;
    }

    // --- remaining_nutrients ---
    const caloriesRemaining = numOrZero(document.getElementById("caloriesRemaining")?.value);
    const proteinRemaining = numOrZero(document.getElementById("proteinRemaining")?.value);
    const fatsRemaining = numOrZero(document.getElementById("fatsRemaining")?.value);
    const carbsRemaining = numOrZero(document.getElementById("carbsRemaining")?.value);

    let remaining_nutrients = null;
    if (
      caloriesRemaining !== null ||
      proteinRemaining !== null ||
      fatsRemaining !== null ||
      carbsRemaining !== null
    ) {
      remaining_nutrients = {
        calories_kcal: caloriesRemaining,
        protein_g: proteinRemaining,
        fats_g: fatsRemaining,
        carbohydrates_g: carbsRemaining,
      };
      Object.keys(remaining_nutrients).forEach((k) => {
        if (remaining_nutrients[k] === null) delete remaining_nutrients[k];
      });
      if (Object.keys(remaining_nutrients).length === 0) remaining_nutrients = null;
    }

    // --- food_preferences ---
    const preferred = parseList(document.getElementById("preferredFoods")?.value || "");
    let food_preferences = null;
    if (preferred.length) {
      food_preferences = { preferred_foods: preferred };
    }

    // --- food_restrictions ---
    const avoided = parseList(document.getElementById("avoidedFoods")?.value || "");
    const unavailable = parseList(document.getElementById("unavailableFoods")?.value || "");
    const allergies = parseList(document.getElementById("allergies")?.value || "");
    let food_restrictions = null;
    if (avoided.length || unavailable.length || allergies.length) {
      food_restrictions = {
        avoided_foods: avoided,
        unavailable_foods: unavailable,
        allergies: allergies,
      };
    }

    const context = {
      user_profile,
      goals,
      current_consumption,
      remaining_nutrients,
      food_preferences,
      food_restrictions,
    };

    const hasAny = Object.values(context).some((v) => v !== null);
    return hasAny ? context : null;
  }

  function buildPayload() {
    const message = messageInput?.value.trim() || "";
    return {
      message,
      session_id: currentSessionId,
      nutritional_context: buildNutritionalContext(),
    };
  }

  // ---------- UI states ----------
  function showEmpty() {
    if (stateEmpty) stateEmpty.hidden = false;
    if (messagesList) messagesList.hidden = true;
    if (stateLoading) stateLoading.hidden = true;
    if (stateError) stateError.hidden = true;
  }

  function showChat() {
    if (stateEmpty) stateEmpty.hidden = true;
    if (messagesList) messagesList.hidden = false;
    if (stateLoading) stateLoading.hidden = true;
    if (stateError) stateError.hidden = true;
  }

  function setLoading(isLoading) {
    if (btnSubmit) {
      btnSubmit.disabled = isLoading;
      btnSubmit.classList.toggle("is-loading", isLoading);
    }
    if (stateLoading) stateLoading.hidden = !isLoading;
    if (isLoading && stateError) stateError.hidden = true;
  }

  // ---------- Message rendering ----------
  function appendMessage(role, content, options = {}) {
    showChat();

    const { imageDataUrl = null, visionResult = null } = options;
    conversation.push({ role, content, imageDataUrl, visionResult });
    persistChatHistory();

    const row = document.createElement("div");
    row.className = `kora-msg kora-msg--${role}`;

    const avatar = document.createElement("div");
    avatar.className = "kora-msg__avatar";
    if (role === "assistant") {
      avatar.innerHTML =
        '<img src="images/k.svg" alt="Kora" width="28" height="28" />';
    } else {
      avatar.innerHTML = "<span>Tú</span>";
    }

    const bubble = document.createElement("div");
    bubble.className = "kora-msg__bubble";

    if (role === "user" && imageDataUrl) {
      const imgWrap = document.createElement("div");
      imgWrap.className = "kora-msg__image";
      const img = document.createElement("img");
      img.src = imageDataUrl;
      img.alt = "Fotografía enviada";
      img.loading = "lazy";
      imgWrap.appendChild(img);
      bubble.appendChild(imgWrap);
    }

    if (role === "assistant") {
      if (visionResult && typeof visionResult === "object") {
        bubble.appendChild(renderVisionResult(visionResult));
      }
      if (content) {
        const textDiv = document.createElement("div");
        textDiv.className = "kora-msg__text";
        textDiv.innerHTML = DOMPurify.sanitize(marked.parse(content));
        bubble.appendChild(textDiv);
      }
    } else if (content) {
      const textNode = document.createElement("div");
      textNode.className = "kora-msg__text";
      textNode.textContent = content;
      bubble.appendChild(textNode);
    }

    row.appendChild(avatar);
    row.appendChild(bubble);

    if (messagesList) messagesList.appendChild(row);

    requestAnimationFrame(() => {
      if (chatContainer) {
        chatContainer.scrollTop = chatContainer.scrollHeight;
      }
    });
  }

  /**
   * Visión: solo clasificación (food + score SVM). No macros.
   */
  function renderVisionResult(result) {
    const card = document.createElement("div");
    card.className = "kora-vision-card";

    const status = result.status || "error";
    const success = result.success === true;
    const predictions = Array.isArray(result.predictions) ? result.predictions : [];
    const message = result.message || "";
    const errorCode = result.error_code || null;

    let titleText = "Análisis de imagen";
    let statusClass = "kora-vision-card__status--error";

    if (status === "identified" && success && predictions.length) {
      titleText = "Clasificación de alimentos";
      statusClass = "kora-vision-card__status--ok";
    } else if (status === "uncertain") {
      titleText = "Identificación incierta";
      statusClass = "kora-vision-card__status--warn";
    } else {
      titleText = "No se pudieron reconocer alimentos";
      statusClass = "kora-vision-card__status--error";
    }

    const header = document.createElement("div");
    header.className = "kora-vision-card__header";
    header.innerHTML = `
      <span class="kora-vision-card__title">${escapeHtml(titleText)}</span>
      <span class="kora-vision-card__status ${statusClass}">${escapeHtml(status)}</span>
    `;
    card.appendChild(header);

    if (message) {
      const msgEl = document.createElement("p");
      msgEl.className = "kora-vision-card__message";
      msgEl.textContent = message;
      card.appendChild(msgEl);
    }

    if (errorCode) {
      const codeEl = document.createElement("p");
      codeEl.className = "kora-vision-card__message";
      codeEl.textContent = `Código: ${errorCode}`;
      card.appendChild(codeEl);
    }

    if (predictions.length) {
      const list = document.createElement("ul");
      list.className = "kora-vision-card__list";

      predictions.forEach((p) => {
        const li = document.createElement("li");
        const food = p.food || "Desconocido";
        const score = typeof p.score === "number" ? p.score : null;
        const scoreLabel = score !== null ? `score SVM: ${score.toFixed(3)}` : "";

        li.innerHTML = `<strong>${escapeHtml(food)}</strong>${
          scoreLabel
            ? ` <span class="kora-vision-card__score">(${scoreLabel})</span>`
            : ""
        }`;
        list.appendChild(li);
      });

      card.appendChild(list);

      const note = document.createElement("p");
      note.className = "kora-vision-card__note";
      note.innerHTML =
        "Esto es una <strong>clasificación</strong> del modelo de visión (no detección completa de ingredientes). " +
        "El score es un valor de decisión SVM, no un porcentaje de certeza. " +
        "La visión <strong>no devuelve</strong> calorías, proteínas, carbohidratos ni grasas. " +
        "La explicación nutricional (si existe) está en la respuesta de texto de Kora debajo.";
      card.appendChild(note);
    } else if (status !== "identified") {
      const empty = document.createElement("p");
      empty.className = "kora-vision-card__empty";
      empty.textContent =
        "No se detectaron alimentos con suficiente confianza, o el análisis falló. Prueba con otra fotografía más clara o con mejor iluminación.";
      card.appendChild(empty);
    }

    return card;
  }

  // ---------- Historial visual local (un solo usuario) ----------
  function persistChatHistory() {
    try {
      // Guardamos solo texto (sin dataURLs grandes) para no saturar localStorage
      const slim = conversation.map((m) => ({
        role: m.role,
        content: m.content,
        hasImage: !!m.imageDataUrl,
        visionResult: m.visionResult || null,
      }));
      localStorage.setItem(CHAT_HISTORY_KEY, JSON.stringify(slim));
    } catch (_) {}
  }

  function loadChatHistory() {
    try {
      const raw = localStorage.getItem(CHAT_HISTORY_KEY);
      if (!raw) return;
      const list = JSON.parse(raw);
      if (!Array.isArray(list) || !list.length) return;

      conversation = [];
      if (messagesList) messagesList.innerHTML = "";

      list.forEach((msg) => {
        appendMessage(msg.role, msg.content || "", {
          visionResult: msg.visionResult || null,
        });
      });
      showChat();
    } catch (_) {}
  }

  function clearConversation() {
    conversation = [];
    if (messagesList) messagesList.innerHTML = "";
    try {
      localStorage.removeItem(CHAT_HISTORY_KEY);
    } catch (_) {}
    showEmpty();
  }

  function renderRecentPlaceholder() {
    if (!recentChats) return;
    recentChats.innerHTML = "";
    const p = document.createElement("p");
    p.className = "kora-sidebar__empty";
    p.textContent =
      "Historial visual de esta sesión (un solo usuario). Usa «Chat nuevo» para limpiar la conversación.";
    recentChats.appendChild(p);
  }

  // ---------- Llamada al agente (FormData) ----------
  async function queryAgentDirect(payload, imageMeta) {
    const body = new FormData();

    body.append("message", payload.message || "");
    // Siempre el mismo session_id persistente
    body.append("session_id", currentSessionId || "");

    // NutritionalContext como JSON string (contrato Form del backend)
    body.append(
      "nutritional_context",
      payload.nutritional_context
        ? JSON.stringify(payload.nutritional_context)
        : "",
    );

    if (imageMeta?.file) {
      body.append(
        "image",
        imageMeta.file,
        imageMeta.name || imageMeta.file.name || "image.jpg",
      );
    }

    const res = await fetch(QUERY_URL, {
      method: "POST",
      headers: {
        Accept: "application/json",
      },
      body,
    });

    let data;
    try {
      data = await res.json();
    } catch (_) {
      throw new Error(
        `Respuesta no válida del agente (HTTP ${res.status}). ¿Está corriendo svc-agent en ${AGENT_API_BASE}?`,
      );
    }

    if (!res.ok) {
      let detail = data.detail || data.message || `Error HTTP ${res.status}`;
      if (Array.isArray(detail)) {
        detail = detail
          .map((e) =>
            e.msg ? `${(e.loc || []).join(".")}: ${e.msg}` : JSON.stringify(e),
          )
          .join("; ");
      }
      throw new Error(String(detail));
    }

    return data;
  }

  // ---------- Main query ----------
  async function sendQuery(payload, isRetry = false, imageMeta = null) {
    setLoading(true);

    lastPayload = payload;
    lastImage = imageMeta;

    appendMessage("user", payload.message, {
      imageDataUrl: imageMeta ? imageMeta.dataUrl : null,
    });

    if (messageInput) {
      messageInput.value = "";
      autoResize();
    }

    if (imageMeta && window.clearSelectedImage) {
      window.clearSelectedImage();
    }

    try {
      const data = await queryAgentDirect(payload, imageMeta);
      const text = data.response ?? "";

      // Si el backend devuelve session_id, lo conservamos (no generamos uno nuevo)
      if (data.session_id) {
        currentSessionId = data.session_id;
        try {
          localStorage.setItem(SESSION_ID_KEY, currentSessionId);
        } catch (_) {}
        updateSessionUI();
      }

      const visionResult = data.vision_result || null;

      appendMessage("assistant", text, {
        visionResult,
      });

      lastPayload = null;
      lastImage = null;
    } catch (err) {
      console.error("Error sending message:", err);

      let msg =
        err.name === "TypeError"
          ? `No se pudo conectar con svc-agent (${AGENT_API_BASE}). Verifica que esté en marcha y que el frontend se sirva desde http://localhost:5500 (CORS).`
          : err.message || "Error desconocido.";

      if (
        String(msg).includes("422") ||
        String(msg).toLowerCase().includes("unprocessable")
      ) {
        msg +=
          " (El backend espera Form/File. Esta versión envía FormData + nutritional_context JSON.)";
      }

      if (errorMessage) errorMessage.textContent = msg;
      if (stateError) stateError.hidden = false;
    } finally {
      setLoading(false);
    }
  }

  // ---------- Event listeners ----------
  if (form) {
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (stateError) stateError.hidden = true;

      const payload = buildPayload();
      const selectedImage = window.getSelectedImage
        ? window.getSelectedImage()
        : null;
      const hasImage = !!selectedImage;

      if (!payload.message && !hasImage) {
        if (errorMessage) {
          errorMessage.textContent =
            "Escribe un mensaje o selecciona una fotografía para continuar.";
        }
        if (stateError) stateError.hidden = false;
        return;
      }

      if (!payload.message && hasImage) {
        payload.message = DEFAULT_IMAGE_MESSAGE;
      }

      let imageMeta = null;
      if (hasImage) {
        const imageData = await window.getSelectedImageAsBase64();
        if (!imageData) {
          if (errorMessage) {
            errorMessage.textContent =
              "No se pudo leer la imagen. Intenta seleccionarla nuevamente.";
          }
          if (stateError) stateError.hidden = false;
          return;
        }
        imageMeta = {
          file: selectedImage,
          name: selectedImage.name,
          dataUrl: imageData.dataUrl,
        };
      }

      await sendQuery(payload, false, imageMeta);
    });
  }

  if (btnRetry) {
    btnRetry.addEventListener("click", () => {
      if (lastPayload) {
        sendQuery(lastPayload, true, lastImage);
      } else {
        form?.requestSubmit();
      }
    });
  }

  if (btnNewChat) {
    btnNewChat.addEventListener("click", () => {
      // Misma sesión persistente; solo limpia la conversación visual
      clearConversation();
      if (messageInput) messageInput.focus();
    });
  }

  document.querySelectorAll(".kora-suggestion").forEach((btn) => {
    btn.addEventListener("click", () => {
      const prompt = btn.getAttribute("data-prompt");
      if (prompt && messageInput) {
        messageInput.value = prompt;
        autoResize();
        form?.requestSubmit();
      }
    });
  });

  function autoResize() {
    if (!messageInput) return;
    messageInput.style.height = "auto";
    messageInput.style.height =
      Math.min(messageInput.scrollHeight, 160) + "px";
  }

  if (messageInput) {
    messageInput.addEventListener("input", autoResize);
    messageInput.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        form?.requestSubmit();
      }
    });
  }

  // Sidebar
  const btnCollapse = document.getElementById("btnCollapseSidebar");
  const btnOpenSidebar = document.getElementById("btnOpenSidebar");
  const sidebar = document.getElementById("sidebar");

  if (btnCollapse && sidebar) {
    btnCollapse.addEventListener("click", () => {
      document.body.classList.add("sidebar-collapsed");
    });
  }
  if (btnOpenSidebar && sidebar) {
    btnOpenSidebar.addEventListener("click", () => {
      document.body.classList.remove("sidebar-collapsed");
    });
  }

  // ---------- Init ----------
  loadContextFromStorage();
  updateSessionUI();
  renderRecentPlaceholder();
  loadChatHistory();
  if (!conversation.length) showEmpty();
})();

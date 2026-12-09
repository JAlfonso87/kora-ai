
(function () {
  "use strict";

  // ---------- API ----------
  const AGENT_API_BASE = "http://localhost:8000";
  const QUERY_URL = `${AGENT_API_BASE}/agent/query`;

  const MANAGEMENT_API_BASE = "http://localhost:8001";
  const CONVERSATIONS_URL =
    `${MANAGEMENT_API_BASE}/api/conversations/`;

  // ---------- Storage ----------
  const STORAGE_KEY = "kora_nutritional_context";
  const USER_ID_STORAGE_KEY = "kora_user_id";
  const CHAT_HISTORY_PREFIX = "kora_chat_history_";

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
  let currentConversationId = null;
  let currentConversationTitle = null;

  let lastPayload = null;
  let lastImage = null;

  let conversationsList = [];
  let isRestoringHistory = false;
  let isLoadingConversation = false;

  let conversation = [];

  // ---------- User ----------
  function getUserId() {
    try {
      return localStorage.getItem(USER_ID_STORAGE_KEY);
    } catch (_) {
      return null;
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
    if (value === "" || value === null || value === undefined) {
      return null;
    }

    const n = Number(value);
    return Number.isFinite(n) && n > 0 ? n : null;
  }

  function numOrZero(value) {
    if (value === "" || value === null || value === undefined) {
      return null;
    }

    const n = Number(value);
    return Number.isFinite(n) && n >= 0 ? n : null;
  }

  function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
  }

  function getLocalHistoryKey(conversationId) {
    return `${CHAT_HISTORY_PREFIX}${conversationId}`;
  }

  function getConversationTitle(message) {
    const clean = String(message || "")
      .replace(/\s+/g, " ")
      .trim();

    if (!clean) return "Nueva conversación";

    return clean.length > 55
      ? clean.substring(0, 55) + "..."
      : clean;
  }

  async function managementRequest(url, options = {}) {
    const response = await fetch(url, {
      ...options,
      headers: {
        Accept: "application/json",
        ...(options.body
          ? { "Content-Type": "application/json" }
          : {}),
        ...(options.headers || {}),
      },
    });

    let data = {};

    try {
      data = await response.json();
    } catch (_) {}

    if (!response.ok) {
      const detail =
        data.detail ||
        data.message ||
        data.error ||
        `Error HTTP ${response.status}`;

      throw new Error(
        typeof detail === "string"
          ? detail
          : JSON.stringify(detail)
      );
    }

    return data;
  }

  // ---------- Context ----------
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

  /**
   * Construye el NutritionalContext esperado por el agente.
   */
  function buildNutritionalContext() {
    loadContextFromStorage();

    // --- user_profile ---
    const age = numOrNull(
      document.getElementById("age")?.value
    );

    const sex =
      document.getElementById("sex")?.value || null;

    const weightKg = numOrNull(
      document.getElementById("weightKg")?.value
    );

    const heightCm = numOrNull(
      document.getElementById("heightCm")?.value
    );

    const activityLevel =
      document.getElementById("activityLevel")?.value || null;

    let user_profile = null;

    if (
      age !== null ||
      sex ||
      weightKg !== null ||
      heightCm !== null ||
      activityLevel
    ) {
      user_profile = {
        age,
        sex,
        weight_kg: weightKg,
        height_cm: heightCm,
        activity_level: activityLevel,
      };

      Object.keys(user_profile).forEach((key) => {
        if (user_profile[key] === null) {
          delete user_profile[key];
        }
      });

      if (!Object.keys(user_profile).length) {
        user_profile = null;
      }
    }

    // --- goals ---
    const primaryGoal =
      document.getElementById("goalPrimary")?.value || null;

    const calorieTarget = numOrNull(
      document.getElementById("calorieTarget")?.value
    );

    const proteinTarget = numOrNull(
      document.getElementById("proteinTarget")?.value
    );

    const fatsTarget = numOrNull(
      document.getElementById("fatsTarget")?.value
    );

    const carbsTarget = numOrNull(
      document.getElementById("carbsTarget")?.value
    );

    let goals = null;

    if (
      primaryGoal ||
      calorieTarget !== null ||
      proteinTarget !== null ||
      fatsTarget !== null ||
      carbsTarget !== null
    ) {
      goals = {
        primary_goal: primaryGoal,
        calorie_target_kcal: calorieTarget,
        protein_target_g: proteinTarget,
        fats_target_g: fatsTarget,
        carbohydrates_target_g: carbsTarget,
      };

      Object.keys(goals).forEach((key) => {
        if (goals[key] === null) delete goals[key];
      });

      if (!Object.keys(goals).length) goals = null;
    }

    // --- current_consumption ---
    const caloriesConsumed = numOrZero(
      document.getElementById("caloriesConsumed")?.value
    );

    const proteinConsumed = numOrZero(
      document.getElementById("proteinConsumed")?.value
    );

    const fatsConsumed = numOrZero(
      document.getElementById("fatsConsumed")?.value
    );

    const carbsConsumed = numOrZero(
      document.getElementById("carbsConsumed")?.value
    );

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

      Object.keys(current_consumption).forEach((key) => {
        if (current_consumption[key] === null) {
          delete current_consumption[key];
        }
      });

      if (!Object.keys(current_consumption).length) {
        current_consumption = null;
      }
    }

    // --- remaining_nutrients ---
    const caloriesRemaining = numOrZero(
      document.getElementById("caloriesRemaining")?.value
    );

    const proteinRemaining = numOrZero(
      document.getElementById("proteinRemaining")?.value
    );

    const fatsRemaining = numOrZero(
      document.getElementById("fatsRemaining")?.value
    );

    const carbsRemaining = numOrZero(
      document.getElementById("carbsRemaining")?.value
    );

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

      Object.keys(remaining_nutrients).forEach((key) => {
        if (remaining_nutrients[key] === null) {
          delete remaining_nutrients[key];
        }
      });

      if (!Object.keys(remaining_nutrients).length) {
        remaining_nutrients = null;
      }
    }

    // --- food_preferences ---
    const preferred = parseList(
      document.getElementById("preferredFoods")?.value || ""
    );

    let food_preferences = null;

    if (preferred.length) {
      food_preferences = {
        preferred_foods: preferred,
      };
    }

    // --- food_restrictions ---
    const avoided = parseList(
      document.getElementById("avoidedFoods")?.value || ""
    );

    const unavailable = parseList(
      document.getElementById("unavailableFoods")?.value || ""
    );

    const allergies = parseList(
      document.getElementById("allergies")?.value || ""
    );

    let food_restrictions = null;

    if (
      avoided.length ||
      unavailable.length ||
      allergies.length
    ) {
      food_restrictions = {
        avoided_foods: avoided,
        unavailable_foods: unavailable,
        allergies,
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

    return Object.values(context).some((value) => value !== null)
      ? context
      : null;
  }

  function buildPayload() {
    return {
      message: messageInput?.value.trim() || "",
      nutritional_context: buildNutritionalContext(),
    };
  }

  // ---------- Conversations API ----------
  async function loadConversations() {
    const userId = getUserId();

    if (!userId) {
      throw new Error(
        "No se encontró el UUID del usuario en localStorage (kora_user_id)."
      );
    }

    const url =
      `${CONVERSATIONS_URL}?user_id=${encodeURIComponent(userId)}`;

    const data = await managementRequest(url);

    conversationsList = Array.isArray(data)
      ? data
      : Array.isArray(data.results)
        ? data.results
        : Array.isArray(data.conversations)
          ? data.conversations
          : [];

    renderRecentChats();

    return conversationsList;
  }

  async function createConversation(title) {
    const userId = getUserId();

    if (!userId) {
      throw new Error(
        "No se encontró el UUID del usuario en localStorage (kora_user_id)."
      );
    }

    const data = await managementRequest(CONVERSATIONS_URL, {
      method: "POST",
      body: JSON.stringify({
        user_id: userId,
        title: title || "Nueva conversación",
      }),
    });

    const created = data.conversation || data;

    if (!created.id) {
      throw new Error(
        "Django creó la conversación, pero no devolvió su identificador."
      );
    }

    currentConversationId = created.id;
    currentConversationTitle =
      created.title || title || "Nueva conversación";

    conversation = [];

    try {
      localStorage.setItem(
        getLocalHistoryKey(currentConversationId),
        JSON.stringify([])
      );
    } catch (_) {}

    await loadConversations();
    updateSessionUI();

    return created;
  }

  async function ensureConversation(title) {
    if (currentConversationId) {
      return currentConversationId;
    }

    const created = await createConversation(title);
    return created.id;
  }

  async function loadServerHistory(conversationId) {
    const userId = getUserId();

    const url =
      `${CONVERSATIONS_URL}${encodeURIComponent(conversationId)}/history/` +
      `?user_id=${encodeURIComponent(userId)}`;

    const data = await managementRequest(url);

    const messages = Array.isArray(data)
      ? data
      : Array.isArray(data.messages)
        ? data.messages
        : Array.isArray(data.history)
          ? data.history
          : [];

    return messages;
  }

  // ---------- Sidebar ----------
  function renderRecentChats() {
    if (!recentChats) return;

    recentChats.innerHTML = "";

    if (!conversationsList.length) {
      const p = document.createElement("p");
      p.className = "kora-sidebar__empty";
      p.textContent = "Todavía no tienes conversaciones.";
      recentChats.appendChild(p);
      return;
    }

    conversationsList.forEach((item) => {
      const button = document.createElement("button");

      button.type = "button";
      button.className = "kora-sidebar__chat";

      if (item.id === currentConversationId) {
        button.classList.add("is-active");
      }

      const title = document.createElement("span");
      title.className = "kora-sidebar__chat-title";
      title.textContent = item.title || "Nueva conversación";

      const date = document.createElement("small");
      date.className = "kora-sidebar__chat-date";

      const dateValue = item.updated_at || item.created_at;

      if (dateValue) {
        const parsed = new Date(dateValue);

        date.textContent = Number.isNaN(parsed.getTime())
          ? ""
          : parsed.toLocaleDateString("es-MX", {
              day: "2-digit",
              month: "short",
              year: "numeric",
            });
      }

      button.appendChild(title);
      button.appendChild(date);

      button.addEventListener("click", () => {
        openConversation(item.id);
      });

      recentChats.appendChild(button);
    });
  }

  async function openConversation(conversationId) {
    if (!conversationId || isLoadingConversation) return;

    if (conversationId === currentConversationId) return;

    isLoadingConversation = true;

    try {
      const selected = conversationsList.find(
        (item) => item.id === conversationId
      );

      currentConversationId = conversationId;
      currentConversationTitle =
        selected?.title || "Conversación";

      conversation = [];

      if (messagesList) messagesList.innerHTML = "";

      updateSessionUI();
      renderRecentChats();

      // Primero se intenta recuperar el historial del servidor.
      let serverMessages = [];

      try {
        serverMessages = await loadServerHistory(conversationId);
      } catch (error) {
        console.warn(
          "No fue posible recuperar el historial del servidor:",
          error
        );
      }

      if (serverMessages.length) {
        restoreMessages(serverMessages);
      } else {
        loadLocalChatHistory(conversationId);
      }

      if (!conversation.length) {
        showEmpty();
      } else {
        showChat();
      }
    } catch (error) {
      console.error("Error al abrir conversación:", error);

      if (errorMessage) {
        errorMessage.textContent =
          error.message || "No se pudo abrir la conversación.";
      }

      if (stateError) stateError.hidden = false;
    } finally {
      isLoadingConversation = false;
    }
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

    if (stateLoading) {
      stateLoading.hidden = !isLoading;
    }

    if (isLoading && stateError) {
      stateError.hidden = true;
    }
  }

  function updateSessionUI() {
    if (!sessionBadge) return;

    if (currentConversationId) {
      const short = currentConversationId.slice(0, 8) + "…";

      sessionBadge.textContent = short;
      sessionBadge.title = currentConversationId;
    } else {
      sessionBadge.textContent = "Nueva conversación";
      sessionBadge.title = "";
    }
  }

  // ---------- Message rendering ----------
  function appendMessage(role, content, options = {}) {
    showChat();

    const {
      imageDataUrl = null,
      visionResult = null,
      hasImage = false,
    } = options;

    conversation.push({
      role,
      content,
      imageDataUrl,
      hasImage: hasImage || !!imageDataUrl,
      visionResult,
    });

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
    } else if (role === "user" && hasImage) {
      const imageLabel = document.createElement("p");
      imageLabel.className = "kora-msg__image-label";
      imageLabel.textContent = "Fotografía enviada";
      bubble.appendChild(imageLabel);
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

    if (messagesList) {
      messagesList.appendChild(row);
    }

    requestAnimationFrame(() => {
      if (chatContainer) {
        chatContainer.scrollTop = chatContainer.scrollHeight;
      }
    });
  }

  // ---------- Restore history ----------
  function restoreMessages(messages) {
    isRestoringHistory = true;

    try {
      conversation = [];
      if (messagesList) messagesList.innerHTML = "";

      messages.forEach((msg) => {
        const role = msg.role || "assistant";

        appendMessage(role, msg.content || "", {
          visionResult: msg.visionResult || msg.vision_result || null,
          hasImage: !!msg.hasImage,
        });
      });
    } finally {
      isRestoringHistory = false;
    }

    // Guarda una copia local del historial recuperado.
    persistChatHistory();
  }

  // ---------- Local history per conversation ----------
  function persistChatHistory() {
    if (isRestoringHistory || !currentConversationId) return;

    try {
      const slim = conversation.map((msg) => ({
        role: msg.role,
        content: msg.content,
        hasImage: !!(msg.hasImage || msg.imageDataUrl),
        visionResult: msg.visionResult || null,
      }));

      localStorage.setItem(
        getLocalHistoryKey(currentConversationId),
        JSON.stringify(slim)
      );
    } catch (error) {
      console.warn("No se pudo guardar el historial local:", error);
    }
  }

  function loadLocalChatHistory(conversationId) {
    try {
      const raw = localStorage.getItem(
        getLocalHistoryKey(conversationId)
      );

      if (!raw) {
        conversation = [];
        if (messagesList) messagesList.innerHTML = "";
        return;
      }

      const list = JSON.parse(raw);

      if (!Array.isArray(list)) return;

      restoreMessages(list);
    } catch (error) {
      console.warn("No se pudo cargar el historial local:", error);
    }
  }

  function clearConversation() {
    // No se elimina el historial ni la conversación del servidor.
    currentConversationId = null;
    currentConversationTitle = null;

    conversation = [];

    if (messagesList) {
      messagesList.innerHTML = "";
    }

    lastPayload = null;
    lastImage = null;

    updateSessionUI();
    renderRecentChats();
    showEmpty();
  }

  // ---------- Vision ----------
  function renderVisionResult(result) {
    const card = document.createElement("div");
    card.className = "kora-vision-card";

    const status = result.status || "error";
    const success = result.success === true;
    const predictions = Array.isArray(result.predictions)
      ? result.predictions
      : [];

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
        const score =
          typeof p.score === "number" ? p.score : null;

        const scoreLabel =
          score !== null ? `score SVM: ${score.toFixed(3)}` : "";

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

  // ---------- Agent API ----------
  async function queryAgentDirect(payload, imageMeta) {
    if (!currentConversationId) {
      throw new Error(
        "No hay una conversación activa para enviar el mensaje."
      );
    }

    const body = new FormData();

    body.append("message", payload.message || "");

    // El ID de la conversación se reutiliza como session_id.
    body.append("session_id", currentConversationId);

    body.append(
      "nutritional_context",
      payload.nutritional_context
        ? JSON.stringify(payload.nutritional_context)
        : ""
    );

    if (imageMeta?.file) {
      body.append(
        "image",
        imageMeta.file,
        imageMeta.name || imageMeta.file.name || "image.jpg"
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
        `Respuesta no válida del agente (HTTP ${res.status}). ¿Está corriendo svc-agent en ${AGENT_API_BASE}?`
      );
    }

    if (!res.ok) {
      let detail =
        data.detail ||
        data.message ||
        `Error HTTP ${res.status}`;

      if (Array.isArray(detail)) {
        detail = detail
          .map((e) =>
            e.msg
              ? `${(e.loc || []).join(".")}: ${e.msg}`
              : JSON.stringify(e)
          )
          .join("; ");
      }

      throw new Error(String(detail));
    }

    return data;
  }

  // ---------- Main query ----------
  async function sendQuery(payload, isRetry = false, imageMeta = null) {
    if (isLoadingConversation) return;

    lastPayload = payload;
    lastImage = imageMeta;

    setLoading(true);

    try {
      // Crear la conversación solamente cuando se envía el primer mensaje.
      if (!currentConversationId) {
        await ensureConversation(
          getConversationTitle(payload.message)
        );
      }

      // Mostrar el mensaje del usuario.
      appendMessage("user", payload.message, {
        imageDataUrl: imageMeta ? imageMeta.dataUrl : null,
        hasImage: !!imageMeta,
      });

      if (messageInput) {
        messageInput.value = "";
        autoResize();
      }

      if (imageMeta && window.clearSelectedImage) {
        window.clearSelectedImage();
      }

      const data = await queryAgentDirect(payload, imageMeta);

      const text = data.response ?? "";
      const visionResult = data.vision_result || null;

      // No sustituimos el ID de la conversación.
      // El UUID creado por Django es el session_id de esta conversación.
      appendMessage("assistant", text, {
        visionResult,
      });

      lastPayload = null;
      lastImage = null;

    } catch (err) {
      console.error("Error sending message:", err);

      let msg =
        err.name === "TypeError"
          ? `No se pudo conectar con el servicio (${AGENT_API_BASE} o ${MANAGEMENT_API_BASE}). Verifica que los contenedores estén en marcha y que el frontend se sirva desde http://localhost:5500 (CORS).`
          : err.message || "Error desconocido.";

      if (
        String(msg).includes("422") ||
        String(msg).toLowerCase().includes("unprocessable")
      ) {
        msg +=
          " (El agente espera Form/File. Esta versión envía FormData + nutritional_context JSON.)";
      }

      if (errorMessage) {
        errorMessage.textContent = msg;
      }

      if (stateError) {
        stateError.hidden = false;
      }

    } finally {
      setLoading(false);
    }
  }

  // ---------- Event listeners ----------
  if (form) {
    form.addEventListener("submit", async (e) => {
      e.preventDefault();

      if (stateError) {
        stateError.hidden = true;
      }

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

        if (stateError) {
          stateError.hidden = false;
        }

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

          if (stateError) {
            stateError.hidden = false;
          }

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
      // No se borra ninguna conversación anterior.
      clearConversation();

      if (messageInput) {
        messageInput.focus();
      }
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

  // ---------- Sidebar ----------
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
  async function init() {
    loadContextFromStorage();

    updateSessionUI();

    if (stateLoading) {
      stateLoading.hidden = true;
    }

    showEmpty();

    const userId = getUserId();

    if (!userId) {
      console.error(
        "No se encontró kora_user_id en localStorage."
      );

      if (recentChats) {
        recentChats.innerHTML = "";

        const p = document.createElement("p");
        p.className = "kora-sidebar__empty";
        p.textContent =
          "No se pudo identificar al usuario para cargar sus conversaciones.";

        recentChats.appendChild(p);
      }

      return;
    }

    try {
      await loadConversations();
    } catch (error) {
      console.error(
        "No se pudieron cargar las conversaciones:",
        error
      );

      if (recentChats) {
        recentChats.innerHTML = "";

        const p = document.createElement("p");
        p.className = "kora-sidebar__empty";
        p.textContent =
          "No se pudo conectar con el historial de conversaciones.";

        recentChats.appendChild(p);
      }
    }
  }

  init();

})();

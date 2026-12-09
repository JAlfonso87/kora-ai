(function () {
  "use strict";

  const AGENT_API_BASE = "http://localhost:8000";
  const CONTEXT_URL = `${AGENT_API_BASE}/agent/context`;
  const STORAGE_KEY = "kora_nutritional_context";
  const SESSION_ID_KEY = "kora_session_id";

  const chat = document.getElementById("chatContainer");
  const context = document.getElementById("contextPanel");
  const composer = document.getElementById("chatComposer");
  const btnContext = document.getElementById("btnOpenContext");
  const btnChat = document.getElementById("btnNewChat");

  if (!chat || !context || !composer || !btnContext) return;

  let formLoaded = false;

  function getSessionId() {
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

  /**
   * Construye NutritionalContext (modelo Pydantic del backend).
   */
  function buildNutritionalContextFromForm() {
    const age = numOrNull(document.getElementById("age")?.value);
    const sex = document.getElementById("sex")?.value || null;
    const weightKg = numOrNull(document.getElementById("weightKg")?.value);
    const heightCm = numOrNull(document.getElementById("heightCm")?.value);
    const activityLevel = document.getElementById("activityLevel")?.value || null;

    let user_profile = null;
    if (age !== null || sex || weightKg !== null || heightCm !== null || activityLevel) {
      user_profile = {
        age,
        sex: sex || null,
        weight_kg: weightKg,
        height_cm: heightCm,
        activity_level: activityLevel || null,
      };
      Object.keys(user_profile).forEach((k) => {
        if (user_profile[k] === null) delete user_profile[k];
      });
      if (!Object.keys(user_profile).length) user_profile = null;
    }

    const primaryGoal = document.getElementById("goalPrimary")?.value || null;
    const calorieTarget = numOrNull(document.getElementById("calorieTarget")?.value);
    const proteinTarget = numOrNull(document.getElementById("proteinTarget")?.value);
    const fatsTarget = numOrNull(document.getElementById("fatsTarget")?.value);
    const carbsTarget = numOrNull(document.getElementById("carbsTarget")?.value);

    let goals = null;
    if (primaryGoal || calorieTarget !== null || proteinTarget !== null || fatsTarget !== null || carbsTarget !== null) {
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
      if (!Object.keys(goals).length) goals = null;
    }

    const caloriesConsumed = numOrZero(document.getElementById("caloriesConsumed")?.value);
    const proteinConsumed = numOrZero(document.getElementById("proteinConsumed")?.value);
    const fatsConsumed = numOrZero(document.getElementById("fatsConsumed")?.value);
    const carbsConsumed = numOrZero(document.getElementById("carbsConsumed")?.value);

    let current_consumption = null;
    if (caloriesConsumed !== null || proteinConsumed !== null || fatsConsumed !== null || carbsConsumed !== null) {
      current_consumption = {
        calories_kcal: caloriesConsumed,
        protein_g: proteinConsumed,
        fats_g: fatsConsumed,
        carbohydrates_g: carbsConsumed,
      };
      Object.keys(current_consumption).forEach((k) => {
        if (current_consumption[k] === null) delete current_consumption[k];
      });
      if (!Object.keys(current_consumption).length) current_consumption = null;
    }

    const caloriesRemaining = numOrZero(document.getElementById("caloriesRemaining")?.value);
    const proteinRemaining = numOrZero(document.getElementById("proteinRemaining")?.value);
    const fatsRemaining = numOrZero(document.getElementById("fatsRemaining")?.value);
    const carbsRemaining = numOrZero(document.getElementById("carbsRemaining")?.value);

    let remaining_nutrients = null;
    if (caloriesRemaining !== null || proteinRemaining !== null || fatsRemaining !== null || carbsRemaining !== null) {
      remaining_nutrients = {
        calories_kcal: caloriesRemaining,
        protein_g: proteinRemaining,
        fats_g: fatsRemaining,
        carbohydrates_g: carbsRemaining,
      };
      Object.keys(remaining_nutrients).forEach((k) => {
        if (remaining_nutrients[k] === null) delete remaining_nutrients[k];
      });
      if (!Object.keys(remaining_nutrients).length) remaining_nutrients = null;
    }

    const preferred = parseList(document.getElementById("preferredFoods")?.value || "");
    let food_preferences = null;
    if (preferred.length) {
      food_preferences = { preferred_foods: preferred };
    }

    const avoided = parseList(document.getElementById("avoidedFoods")?.value || "");
    const unavailable = parseList(document.getElementById("unavailableFoods")?.value || "");
    const allergies = parseList(document.getElementById("allergies")?.value || "");
    let food_restrictions = null;
    if (avoided.length || unavailable.length || allergies.length) {
      food_restrictions = {
        avoided_foods: avoided,
        unavailable_foods: unavailable,
        allergies,
      };
    }

    const payload = {
      user_profile,
      goals,
      current_consumption,
      remaining_nutrients,
      food_preferences,
      food_restrictions,
    };

    const hasAny = Object.values(payload).some((v) => v !== null);
    return hasAny ? payload : null;
  }

  /**
   * POST /agent/context?session_id=<uuid>
   * Body: JSON NutritionalContext
   */
  async function sendContextToBackend(nutritionalContext) {
    const sessionId = getSessionId();
    const url = `${CONTEXT_URL}?session_id=${encodeURIComponent(sessionId)}`;

    const res = await fetch(url, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
      },
      body: JSON.stringify(nutritionalContext || {}),
    });

    let data = null;
    try {
      data = await res.json();
    } catch (_) {
      data = null;
    }

    if (!res.ok) {
      let detail = (data && (data.detail || data.message)) || `HTTP ${res.status}`;
      if (Array.isArray(detail)) {
        detail = detail
          .map((e) => (e.msg ? `${(e.loc || []).join(".")}: ${e.msg}` : JSON.stringify(e)))
          .join("; ");
      }
      throw new Error(String(detail));
    }

    return data;
  }

  async function loadContextForm() {
    if (formLoaded) return;

    try {
      const res = await fetch("context-form.html");
      if (!res.ok) throw new Error("No se pudo cargar el formulario");
      const html = await res.text();
      context.innerHTML = html;
      formLoaded = true;
      initContextLogic();
    } catch (err) {
      context.innerHTML = `
        <div style="padding: 2rem; color: #c00;">
          <p>Error al cargar el formulario de perfil nutricional.</p>
          <p style="font-size: 0.9em; color: #666;">${err.message}</p>
        </div>`;
      console.error(err);
    }
  }

  function openContext() {
    chat.hidden = true;
    composer.hidden = true;
    context.hidden = false;
    loadContextForm();
  }

  function openChat() {
    context.hidden = true;
    chat.hidden = false;
    composer.hidden = false;
  }

  btnContext.addEventListener("click", openContext);
  if (btnChat) {
    btnChat.addEventListener("click", openChat);
  }

  function initContextLogic() {
    const fields = [
      "age",
      "sex",
      "activityLevel",
      "weightKg",
      "heightCm",
      "goalPrimary",
      "calorieTarget",
      "proteinTarget",
      "fatsTarget",
      "carbsTarget",
      "caloriesConsumed",
      "proteinConsumed",
      "fatsConsumed",
      "carbsConsumed",
      "caloriesRemaining",
      "proteinRemaining",
      "fatsRemaining",
      "carbsRemaining",
      "preferredFoods",
      "avoidedFoods",
      "allergies",
      "unavailableFoods",
    ];

    function load() {
      try {
        const raw = localStorage.getItem(STORAGE_KEY);
        if (!raw) return;
        const data = JSON.parse(raw);
        fields.forEach((id) => {
          const el = document.getElementById(id);
          if (el && data[id] !== undefined && data[id] !== null) {
            el.value = data[id];
          }
        });
      } catch (_) {}
    }

    function showStatus(text, ok) {
      const status = document.getElementById("contextStatus");
      if (!status) return;
      status.hidden = false;
      status.textContent = text;
      status.className = "kora-context-status" + (ok ? " is-ok" : " is-error");
      setTimeout(() => {
        status.hidden = true;
      }, 4500);
    }

    async function save() {
      const data = {};
      fields.forEach((id) => {
        const el = document.getElementById(id);
        data[id] = el ? el.value : "";
      });
      localStorage.setItem(STORAGE_KEY, JSON.stringify(data));

      const nutritionalContext = buildNutritionalContextFromForm();
      const sessionId = getSessionId();

      const btn = document.getElementById("btnSaveContext");
      if (btn) btn.disabled = true;

      try {
        await sendContextToBackend(nutritionalContext);
        showStatus(
          `Perfil guardado y enviado a /agent/context (session_id: ${sessionId.slice(0, 8)}…). Kora lo usará en esta sesión.`,
          true,
        );
      } catch (err) {
        console.error("Error enviando contexto al backend:", err);
        showStatus(
          `Guardado en el navegador, pero no se pudo enviar al backend: ${err.message || err}. ¿Está svc-agent en ${AGENT_API_BASE}?`,
          false,
        );
      } finally {
        if (btn) btn.disabled = false;
      }
    }

    function clear() {
      fields.forEach((id) => {
        const el = document.getElementById(id);
        if (el) el.value = "";
      });
      localStorage.removeItem(STORAGE_KEY);
      showStatus("Perfil eliminado del navegador.", true);
    }

    document.getElementById("btnSaveContext")?.addEventListener("click", save);
    document.getElementById("btnClearContext")?.addEventListener("click", clear);

    document.getElementById("btnFillExample")?.addEventListener("click", () => {
      const example = {
        age: "22",
        sex: "male",
        activityLevel: "moderate",
        weightKg: "72.5",
        heightCm: "175",
        goalPrimary: "muscle_gain",
        calorieTarget: "2600",
        proteinTarget: "150",
        fatsTarget: "75",
        carbsTarget: "325",
        caloriesConsumed: "1200",
        proteinConsumed: "65",
        fatsConsumed: "35",
        carbsConsumed: "140",
        caloriesRemaining: "1400",
        proteinRemaining: "85",
        fatsRemaining: "40",
        carbsRemaining: "185",
        preferredFoods: "chicken, rice, oatmeal",
        avoidedFoods: "broccoli",
        allergies: "peanuts",
        unavailableFoods: "salmon",
      };
      Object.keys(example).forEach((id) => {
        const el = document.getElementById(id);
        if (el) el.value = example[id];
      });
    });

    load();
  }
})();

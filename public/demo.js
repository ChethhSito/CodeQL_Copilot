const statusDot = document.querySelector("#status-dot");
const statusTitle = document.querySelector("#status-title");
const statusDetail = document.querySelector("#status-detail");
const refreshStatus = document.querySelector("#refresh-status");

const normalButton = document.querySelector("#run-normal");
const protectedButton = document.querySelector("#run-protected");
const limitButton = document.querySelector("#run-limit");

const normalResult = document.querySelector("#normal-result");
const protectedResult = document.querySelector("#protected-result");
const limitResult = document.querySelector("#limit-result");

function setBusy(button, busy, busyText) {
  if (!button.dataset.label) button.dataset.label = button.textContent;
  button.disabled = busy;
  button.textContent = busy ? busyText : button.dataset.label;
}

function renderMessage(container, type, title, detail) {
  container.className = `result-panel ${type}`;
  container.replaceChildren();
  const strong = document.createElement("strong");
  strong.textContent = title;
  const paragraph = document.createElement("p");
  paragraph.textContent = detail;
  container.append(strong, paragraph);
}

async function checkStatus() {
  statusDot.className = "status-dot";
  statusTitle.textContent = "Comprobando el laboratorio";
  statusDetail.textContent = "Consultando el endpoint de salud";
  refreshStatus.disabled = true;

  try {
    const response = await fetch("/health", { cache: "no-store" });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = await response.json();
    statusDot.classList.add("ready");
    statusTitle.textContent = "Aplicación disponible";
    statusDetail.textContent = data.status === "ok" ? "Node.js respondió correctamente" : "Respuesta recibida";
  } catch (error) {
    statusDot.classList.add("error");
    statusTitle.textContent = "Aplicación no disponible";
    statusDetail.textContent = "Inicia PostgreSQL y ejecuta npm start";
  } finally {
    refreshStatus.disabled = false;
  }
}

normalButton.addEventListener("click", async () => {
  setBusy(normalButton, true, "Consultando...");
  renderMessage(normalResult, "warning", "Consulta en curso", "Esperando la respuesta de PostgreSQL.");

  try {
    const response = await fetch("/api/products?category=perifericos", { cache: "no-store" });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || `HTTP ${response.status}`);

    normalResult.className = "result-panel success";
    normalResult.replaceChildren();
    const title = document.createElement("strong");
    title.textContent = `${data.products.length} productos encontrados`;
    const list = document.createElement("ul");
    list.className = "product-list";
    data.products.forEach((product) => {
      const item = document.createElement("li");
      item.textContent = `${product.name} — S/ ${Number(product.price).toFixed(2)}`;
      list.append(item);
    });
    normalResult.append(title, list);
  } catch (error) {
    renderMessage(normalResult, "error", "No se pudo consultar PostgreSQL", error.message);
  } finally {
    setBusy(normalButton, false, "");
  }
});

protectedButton.addEventListener("click", async () => {
  setBusy(protectedButton, true, "Comprobando...");
  renderMessage(protectedResult, "warning", "Entrada enviada", "La categoría se procesa como un valor de $1.");

  const payload = "perifericos' OR '1'='1";
  const params = new URLSearchParams({ category: payload });

  try {
    const response = await fetch(`/api/products?${params}`, { cache: "no-store" });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || `HTTP ${response.status}`);

    if (data.products.length === 0) {
      renderMessage(
        protectedResult,
        "success",
        "Consulta protegida",
        "Se obtuvieron 0 productos. La entrada no cambió la instrucción SQL.",
      );
    } else {
      renderMessage(
        protectedResult,
        "error",
        "Resultado inesperado",
        `La consulta devolvió ${data.products.length} productos y debe revisarse.`,
      );
    }
  } catch (error) {
    renderMessage(protectedResult, "error", "No se completó la prueba", error.message);
  } finally {
    setBusy(protectedButton, false, "");
  }
});

limitButton.addEventListener("click", async () => {
  setBusy(limitButton, true, "Enviando solicitudes...");
  limitResult.className = "result-panel warning";
  limitResult.innerHTML = `
    <strong>Prueba en curso</strong>
    <p id="limit-progress">0 solicitudes enviadas</p>
    <div class="request-meter" aria-hidden="true"><span></span></div>
  `;

  const progress = limitResult.querySelector("#limit-progress");
  const meter = limitResult.querySelector(".request-meter span");
  let firstLimitedRequest = null;
  let successful = 0;

  try {
    for (let requestNumber = 1; requestNumber <= 35; requestNumber += 1) {
      const response = await fetch(`/health?rate-demo=${Date.now()}-${requestNumber}`, { cache: "no-store" });
      if (response.status === 429 && firstLimitedRequest === null) {
        firstLimitedRequest = requestNumber;
      }
      if (response.ok) successful += 1;

      progress.textContent = `${requestNumber} solicitudes enviadas — último código: ${response.status}`;
      meter.style.width = `${(requestNumber / 35) * 100}%`;

      if (firstLimitedRequest !== null) break;
    }

    if (firstLimitedRequest !== null) {
      renderMessage(
        limitResult,
        "success",
        `Rate limiting activo: HTTP 429 en la solicitud ${firstLimitedRequest}`,
        `${successful} solicitudes de esta prueba recibieron HTTP 200. El contador también incluye las consultas anteriores.`,
      );
    } else {
      renderMessage(
        limitResult,
        "error",
        "No se recibió HTTP 429",
        "Revisa que express-rate-limit esté activo y reinicia la aplicación antes de intentarlo nuevamente.",
      );
    }
  } catch (error) {
    renderMessage(limitResult, "error", "La prueba se interrumpió", error.message);
  } finally {
    setBusy(limitButton, false, "");
  }
});

refreshStatus.addEventListener("click", checkStatus);
checkStatus();

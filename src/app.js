const express = require("express");
const RateLimit = require("express-rate-limit");
const path = require("path");

/**
 * Crea la aplicación con una conexión inyectable para poder probar el flujo
 * sin depender de una base de datos real.
 */
function createApp(pool) {
  const app = express();
  app.use(express.json());
  app.use(express.static(path.join(__dirname, "..", "public")));

  // Evita que un cliente sature los endpoints del laboratorio con solicitudes.
  const limiter = RateLimit({
    windowMs: 60 * 1000,
    max: 30,
    standardHeaders: true,
    legacyHeaders: false,
  });
  app.use(limiter);

  app.get("/health", (_req, res) => {
    res.json({ status: "ok" });
  });

  // LABORATORIO VULNERABLE: concatenar entrada externa permite SQL injection.
  app.get("/api/products", async (req, res, next) => {
    try {
      const category = req.query.category || "general";
      const sql =
        "SELECT id, name, category, price FROM products WHERE category = '" +
        category +
        "' ORDER BY name";

      const result = await pool.query(sql);
      res.json({ products: result.rows });
    } catch (error) {
      next(error);
    }
  });

  // LABORATORIO VULNERABLE: caso simple para la consulta QL creada por el grupo.
  app.get("/api/evaluate", (req, res) => {
    if (process.env.ENABLE_EVAL_LAB !== "true") {
      return res.status(404).json({ error: "Caso eval deshabilitado" });
    }

    const expression = String(req.query.expression || "0");
    const result = eval(expression);
    res.json({ result });
  });

  // DEMO DE VIDEO VULNERABLE: caso nuevo para que el PR muestre la alerta.
  // Permanece deshabilitado por defecto y nunca debe habilitarse en producción.
  app.get("/api/evaluate-video", (req, res) => {
    if (process.env.ENABLE_EVAL_VIDEO !== "true") {
      return res.status(404).json({ error: "Demo eval deshabilitada" });
    }

    const videoExpression = String(req.query.videoExpression || "0");
    const videoResult = eval(videoExpression);
    res.json({ result: videoResult });
  });

  app.use((error, _req, res, _next) => {
    res.status(500).json({ error: "Error interno del laboratorio" });
  });

  return app;
}

module.exports = { createApp };

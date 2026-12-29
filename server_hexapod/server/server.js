// HTTP <-> UDP bridge.  Run: npm i express cors && node server.js
const express = require("express");
const cors = require("cors");
const dgram = require("dgram");

const UDP_HOST = "192.168.137.224";
const UDP_PORT = Number(5005);
const HTTP_PORT = 3001;

const udp = dgram.createSocket("udp4");
const app = express();
app.use(cors());
app.use(express.json());

let positions = null; // last 18 values reported by the robot
let receivedAt = 0;

udp.on("message", (msg, rinfo) => {
  if (rinfo.address !== UDP_HOST) return;
  const [tag, data] = msg.toString().split("|");
  if (tag !== "POS" || !data) return;
  const values = data.split(",").map(Number);
  if (values.length !== 18 || values.some(Number.isNaN)) return;
  positions = values;
  receivedAt = Date.now();
});

app.post("/send", (req, res) => {
  const { state, choice, sliders } = req.body;
  const parts = `${state}|${choice}|${sliders.join(",")}`;
  console.log("Sending UDP:", parts);
  udp.send(parts, UDP_PORT, UDP_HOST, (err) => {
    if (err) return res.status(500).json({ ok: false, error: err.message });
    res.json({ ok: true });
  });
});

app.get("/positions", (req, res) => {
  res.json({ positions, age: positions ? Date.now() - receivedAt : null });
});

app.listen(HTTP_PORT, "0.0.0.0", () =>
  console.log(`Bridge on :${HTTP_PORT} -> udp://${UDP_HOST}:${UDP_PORT}`)
);
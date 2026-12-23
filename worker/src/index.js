// ============================================================
// Cloudflare Worker API Proxy สำหรับเกม "หุ่นรบประลองปัญญา" (GitHub Storage)
// เก็บ GITHUB_TOKEN และ ADMIN_PASSWORD เป็น Worker Secrets (ไม่หลุดไปฝั่ง Browser)
// ============================================================

const ADMIN_TOKENS = new Map(); // token -> expireAtMs (ในหน่วยความจำ isolate; แนะนำผูก KV ถ้าต้องการถาวรข้าม PoP)

function corsHeaders(env, origin) {
  const allow = env.ALLOWED_ORIGIN && env.ALLOWED_ORIGIN !== "*" ? env.ALLOWED_ORIGIN : (origin || "*");
  return {
    "Access-Control-Allow-Origin": allow,
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, Authorization",
    "Cache-Control": "no-store"
  };
}

function jsonResp(data, status, env, origin) {
  return new Response(JSON.stringify(data), {
    status: status || 200,
    headers: { "Content-Type": "application/json; charset=utf-8", ...corsHeaders(env, origin) }
  });
}

function encodeBase64Utf8(str) {
  const bytes = new TextEncoder().encode(str);
  let bin = "";
  for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
  return btoa(bin);
}

function decodeBase64Utf8(b64) {
  const clean = String(b64 || "").replace(/\s+/g, "");
  const bin = atob(clean);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return new TextDecoder().decode(bytes);
}

function ghHeaders(env) {
  if (!env.GITHUB_TOKEN) throw new Error("ยังไม่ได้ตั้งค่า Worker secret: GITHUB_TOKEN");
  return {
    "Authorization": `Bearer ${env.GITHUB_TOKEN}`,
    "Accept": "application/vnd.github+json",
    "User-Agent": "hunrob-github-api",
    "X-GitHub-Api-Version": "2022-11-28"
  };
}

function ghContentsUrl(env, filePath) {
  const owner = encodeURIComponent(env.GITHUB_OWNER);
  const repo = encodeURIComponent(env.GITHUB_REPO);
  const cleanPath = filePath.replace(/^\/+/, "");
  return `https://api.github.com/repos/${owner}/${repo}/contents/${cleanPath}`;
}

async function readRepoJson(env, filePath, fallback) {
  const url = `${ghContentsUrl(env, filePath)}?ref=${encodeURIComponent(env.GITHUB_BRANCH || "main")}`;
  const res = await fetch(url, { headers: ghHeaders(env) });
  if (res.status === 404) return { data: fallback, sha: null };
  if (!res.ok) throw new Error(`GitHub read failed (${res.status}): ${await res.text()}`);
  const meta = await res.json();
  const text = decodeBase64Utf8(meta.content);
  return { data: JSON.parse(text), sha: meta.sha };
}

async function writeRepoJson(env, filePath, dataObj, message, sha) {
  const body = {
    message: message || `Update ${filePath}`,
    content: encodeBase64Utf8(JSON.stringify(dataObj, null, 2)),
    branch: env.GITHUB_BRANCH || "main"
  };
  if (sha) body.sha = sha;
  const res = await fetch(ghContentsUrl(env, filePath), {
    method: "PUT",
    headers: { ...ghHeaders(env), "Content-Type": "application/json" },
    body: JSON.stringify(body)
  });
  if (!res.ok) throw new Error(`GitHub write failed (${res.status}): ${await res.text()}`);
  return await res.json();
}

function isQuestionComplete(q) {
  const c = Number(q.correct);
  return (
    String(q.question || "").trim() !== "" &&
    String(q.choice1 || "").trim() !== "" &&
    String(q.choice2 || "").trim() !== "" &&
    String(q.choice3 || "").trim() !== "" &&
    String(q.choice4 || "").trim() !== "" &&
    c >= 1 && c <= 4
  );
}

function makeId(prefix) {
  return `${prefix}_${crypto.randomUUID().replace(/-/g, "").slice(0, 12)}`;
}

function nowText() {
  return new Date().toISOString().replace("T", " ").slice(0, 19);
}

function verifyAdmin(token) {
  if (!token || typeof token !== "string") return false;
  const exp = ADMIN_TOKENS.get(token);
  if (!exp) return false;
  if (Date.now() > exp) {
    ADMIN_TOKENS.delete(token);
    return false;
  }
  return true;
}

function assertAdmin(token) {
  if (!verifyAdmin(token)) throw new Error("ไม่มีสิทธิ์ดำเนินการ กรุณาเข้าสู่ระบบผู้ดูแลใหม่");
}

export default {
  async fetch(request, env) {
    const origin = request.headers.get("Origin") || "";
    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: corsHeaders(env, origin) });
    }

    try {
      const url = new URL(request.url);
      const path = url.pathname;

      if (request.method === "GET" && path === "/api/health") {
        return jsonResp({ ok: true, service: "hunrob-github-api" }, 200, env, origin);
      }

      if (request.method !== "POST") {
        return jsonResp({ ok: false, message: "Method not allowed" }, 405, env, origin);
      }

      const body = await request.json().catch(() => ({}));
      const action = String(body.action || "");
      const token = String(body.token || "");

      if (action === "loginAdmin") {
        const expected = String(env.ADMIN_PASSWORD || "");
        if (!expected) return jsonResp({ ok: false, message: "ยังไม่ได้ตั้งค่า Worker secret: ADMIN_PASSWORD" }, 500, env, origin);
        if (String(body.passwordInput || "") === expected) {
          const newTok = crypto.randomUUID();
          ADMIN_TOKENS.set(newTok, Date.now() + 6 * 60 * 60 * 1000);
          return jsonResp({ ok: true, token: newTok, message: "เข้าสู่ระบบผู้ดูแลสำเร็จ" }, 200, env, origin);
        }
        return jsonResp({ ok: false, message: "รหัสผ่านไม่ถูกต้อง" }, 200, env, origin);
      }

      if (action === "logoutAdmin") {
        if (token) ADMIN_TOKENS.delete(token);
        return jsonResp({ ok: true, message: "ออกจากระบบแล้ว" }, 200, env, origin);
      }

      if (action === "saveMatchResult") {
        const payload = body.payload || {};
        const matchesFile = await readRepoJson(env, "data/matches.json", []);
        const matchId = makeId("M");
        const ts = nowText();
        matchesFile.data.push({
          id: matchId,
          playedAt: ts,
          setNames: String(payload.setNames || ""),
          winner: String(payload.winner || ""),
          p1Correct: Number(payload.p1Correct) || 0,
          p1Wrong: Number(payload.p1Wrong) || 0,
          p2Correct: Number(payload.p2Correct) || 0,
          p2Wrong: Number(payload.p2Wrong) || 0,
          p1Build: String(payload.p1Build || ""),
          p2Build: String(payload.p2Build || ""),
          durationSec: Math.max(0, Math.round(Number(payload.durationSec) || 0))
        });
        await writeRepoJson(env, "data/matches.json", matchesFile.data, `Save match ${matchId}`, matchesFile.sha);
        return jsonResp({ ok: true, matchId, playedAt: ts }, 200, env, origin);
      }

      // Admin-only routes
      if (action === "getAdminSetQuestions") {
        assertAdmin(token);
        const qFile = await readRepoJson(env, "data/questions.json", []);
        const list = qFile.data
          .filter((q) => q.setId === String(body.setId))
          .sort((a, b) => (Number(a.order) || 0) - (Number(b.order) || 0))
          .map((q) => ({ ...q, imageId: q.imageUrl || "", complete: isQuestionComplete(q) }));
        return jsonResp({ ok: true, questions: list }, 200, env, origin);
      }

      if (action === "saveQuestionSet") {
        assertAdmin(token);
        const s = body.setData || {};
        const name = String(s.name || "").trim();
        const subject = String(s.subject || "").trim();
        if (!name || !subject) return jsonResp({ ok: false, message: "กรุณากรอกชื่อชุดคำถามและวิชาให้ครบถ้วน" }, 200, env, origin);
        const file = await readRepoJson(env, "data/sets.json", []);
        const ts = nowText();
        let id = s.id ? String(s.id) : makeId("SET");
        if (s.id) {
          const target = file.data.find((x) => x.id === id);
          if (!target) return jsonResp({ ok: false, message: "ไม่พบชุดคำถามที่ต้องการแก้ไข" }, 200, env, origin);
          target.name = name;
          target.subject = subject;
          target.active = !!s.active;
          target.updatedAt = ts;
        } else {
          file.data.push({ id, name, subject, active: !!s.active, createdAt: ts, updatedAt: ts });
        }
        await writeRepoJson(env, "data/sets.json", file.data, `Save set ${id}`, file.sha);
        return jsonResp({ ok: true, id, message: s.id ? "บันทึกการแก้ไขชุดคำถามแล้ว" : "เพิ่มชุดคำถามเรียบร้อยแล้ว" }, 200, env, origin);
      }

      if (action === "toggleSetActive") {
        assertAdmin(token);
        const file = await readRepoJson(env, "data/sets.json", []);
        const target = file.data.find((x) => x.id === String(body.setId));
        if (!target) return jsonResp({ ok: false, message: "ไม่พบชุดคำถาม" }, 200, env, origin);
        target.active = !!body.active;
        target.updatedAt = nowText();
        await writeRepoJson(env, "data/sets.json", file.data, `Toggle set ${body.setId}`, file.sha);
        return jsonResp({ ok: true, message: body.active ? "เปิดใช้งานชุดคำถามแล้ว" : "ปิดใช้งานชุดคำถามแล้ว" }, 200, env, origin);
      }

      if (action === "duplicateQuestionSet") {
        assertAdmin(token);
        const setsFile = await readRepoJson(env, "data/sets.json", []);
        const src = setsFile.data.find((x) => x.id === String(body.setId));
        if (!src) return jsonResp({ ok: false, message: "ไม่พบชุดคำถามต้นฉบับ" }, 200, env, origin);
        const ts = nowText();
        const newSetId = makeId("SET");
        setsFile.data.push({ ...src, id: newSetId, name: `${src.name} (สำเนา)`, createdAt: ts, updatedAt: ts });
        await writeRepoJson(env, "data/sets.json", setsFile.data, `Duplicate set ${src.id}`, setsFile.sha);

        const qFile = await readRepoJson(env, "data/questions.json", []);
        const copies = qFile.data.filter((q) => q.setId === src.id).map((q) => ({ ...q, id: makeId("Q"), setId: newSetId, updatedAt: ts }));
        if (copies.length > 0) {
          qFile.data.push(...copies);
          await writeRepoJson(env, "data/questions.json", qFile.data, `Copy questions for ${newSetId}`, qFile.sha);
        }
        return jsonResp({ ok: true, newSetId, message: "ทำสำเนาชุดคำถามเรียบร้อยแล้ว" }, 200, env, origin);
      }

      if (action === "deleteQuestionSet") {
        assertAdmin(token);
        const setId = String(body.setId);
        const setsFile = await readRepoJson(env, "data/sets.json", []);
        const nextSets = setsFile.data.filter((x) => x.id !== setId);
        await writeRepoJson(env, "data/sets.json", nextSets, `Delete set ${setId}`, setsFile.sha);

        const qFile = await readRepoJson(env, "data/questions.json", []);
        const nextQs = qFile.data.filter((q) => q.setId !== setId);
        await writeRepoJson(env, "data/questions.json", nextQs, `Delete questions of ${setId}`, qFile.sha);
        return jsonResp({ ok: true, message: "ลบชุดคำถามเรียบร้อยแล้ว" }, 200, env, origin);
      }

      if (action === "saveQuestion") {
        assertAdmin(token);
        const q = body.qData || {};
        const qFile = await readRepoJson(env, "data/questions.json", []);
        const ts = nowText();
        const correct = Math.min(4, Math.max(1, Number(q.correct) || 1));
        let id = q.id ? String(q.id) : makeId("Q");
        if (q.id) {
          const target = qFile.data.find((x) => x.id === id);
          if (!target) return jsonResp({ ok: false, message: "ไม่พบคำถามที่ต้องการแก้ไข" }, 200, env, origin);
          target.question = String(q.question || "").trim();
          target.choice1 = String(q.choice1 || "").trim();
          target.choice2 = String(q.choice2 || "").trim();
          target.choice3 = String(q.choice3 || "").trim();
          target.choice4 = String(q.choice4 || "").trim();
          target.correct = correct;
          target.updatedAt = ts;
        } else {
          const order = qFile.data.filter((x) => x.setId === String(q.setId)).length + 1;
          qFile.data.push({
            id,
            setId: String(q.setId),
            order,
            question: String(q.question || "").trim(),
            choice1: String(q.choice1 || "").trim(),
            choice2: String(q.choice2 || "").trim(),
            choice3: String(q.choice3 || "").trim(),
            choice4: String(q.choice4 || "").trim(),
            correct,
            imageUrl: "",
            updatedAt: ts
          });
        }
        await writeRepoJson(env, "data/questions.json", qFile.data, `Save question ${id}`, qFile.sha);
        return jsonResp({ ok: true, id, message: q.id ? "บันทึกการแก้ไขคำถามแล้ว" : "เพิ่มคำถามเรียบร้อยแล้ว" }, 200, env, origin);
      }

      if (action === "bulkAddQuestions") {
        assertAdmin(token);
        const setId = String(body.setId || "");
        const lines = String(body.rawText || "").split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
        if (!setId || lines.length === 0) return jsonResp({ ok: false, message: "กรุณาเลือกชุดและวางคำถามอย่างน้อย 1 บรรทัด" }, 200, env, origin);
        const qFile = await readRepoJson(env, "data/questions.json", []);
        let nextOrder = qFile.data.filter((x) => x.setId === setId).length + 1;
        const ts = nowText();
        let incomplete = 0;

        for (const line of lines) {
          const parts = line.split("|").map((p) => p.trim());
          const rawChoices = [
            { text: parts[1] || "", ok: true },
            { text: parts[2] || "", ok: false },
            { text: parts[3] || "", ok: false },
            { text: parts[4] || "", ok: false }
          ];
          for (let i = rawChoices.length - 1; i > 0; i--) {
            const j = Math.floor(Math.random() * (i + 1));
            const tmp = rawChoices[i]; rawChoices[i] = rawChoices[j]; rawChoices[j] = tmp;
          }
          const obj = {
            id: makeId("Q"),
            setId,
            order: nextOrder++,
            question: parts[0] || "",
            choice1: rawChoices[0].text,
            choice2: rawChoices[1].text,
            choice3: rawChoices[2].text,
            choice4: rawChoices[3].text,
            correct: rawChoices.findIndex((c) => c.ok) + 1,
            imageUrl: "",
            updatedAt: ts
          };
          if (!isQuestionComplete(obj)) incomplete++;
          qFile.data.push(obj);
        }
        await writeRepoJson(env, "data/questions.json", qFile.data, `Bulk add ${lines.length} questions`, qFile.sha);
        return jsonResp({
          ok: true,
          added: lines.length,
          incomplete,
          message: `เพิ่มคำถามสำเร็จ ${lines.length} ข้อ${incomplete > 0 ? ` (ไม่ครบ ${incomplete} ข้อ)` : ""}`
        }, 200, env, origin);
      }

      if (action === "deleteQuestion") {
        assertAdmin(token);
        const qId = String(body.questionId);
        const qFile = await readRepoJson(env, "data/questions.json", []);
        const nextQs = qFile.data.filter((q) => q.id !== qId);
        await writeRepoJson(env, "data/questions.json", nextQs, `Delete question ${qId}`, qFile.sha);
        return jsonResp({ ok: true, message: "ลบคำถามเรียบร้อยแล้ว" }, 200, env, origin);
      }

      if (action === "saveGameSettings") {
        assertAdmin(token);
        const s = body.settingsObj || {};
        const timePerQuestion = ["10", "20", "30", "0"].includes(String(s.timePerQuestion)) ? String(s.timePerQuestion) : "20";
        const matchLength = ["short", "normal", "long"].includes(String(s.matchLength)) ? String(s.matchLength) : "normal";
        const file = await readRepoJson(env, "data/settings.json", { timePerQuestion: "20", matchLength: "normal" });
        const next = { timePerQuestion, matchLength };
        await writeRepoJson(env, "data/settings.json", next, "Update game settings", file.sha);
        return jsonResp({ ok: true, settings: next, message: "บันทึกการตั้งค่าเกมแล้ว" }, 200, env, origin);
      }

      return jsonResp({ ok: false, message: `Unknown action: ${action}` }, 400, env, origin);
    } catch (err) {
      return jsonResp({ ok: false, message: err.message || String(err) }, 500, env, origin);
    }
  }
};

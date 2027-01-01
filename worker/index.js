const OWNER = "godmode365";
const REPO = "Vickxx-Reels-AI";
const WORKFLOW = "vickxx-reel.yml";
const BRANCH = "main";
const VOICE = "ta-IN-ValluvarNeural";

const cors = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type",
  "Content-Type": "application/json",
  "Cache-Control": "no-store"
};

const reply = (data, status = 200) =>
  new Response(JSON.stringify(data), { status, headers: cors });

export default {
  async fetch(request, env) {
    if (request.method === "OPTIONS") return new Response(null, { headers: cors });
    if (request.method !== "POST" || new URL(request.url).pathname !== "/generate") {
      return reply({ error: "Not found" }, 404);
    }
    if (!env.GITHUB_TOKEN) return reply({ error: "GITHUB_TOKEN secret is missing" }, 500);

    try {
      const body = await request.json();
      const topic = String(body.topic || "").trim();
      const script = String(body.script || "").trim();
      const keywords = String(body.keywords || "").trim();
      if (!topic || !script || !keywords) {
        return reply({ error: "Topic, Tamil Script and Keywords are required" }, 400);
      }
      if (topic.length > 300 || script.length > 12000 || keywords.length > 1000) {
        return reply({ error: "Input too long" }, 400);
      }

      const response = await fetch(
        `https://api.github.com/repos/${OWNER}/${REPO}/actions/workflows/${WORKFLOW}/dispatches`,
        {
          method: "POST",
          headers: {
            "Authorization": `Bearer ${env.GITHUB_TOKEN}`,
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json",
            "User-Agent": "Vickxx-Reels-AI"
          },
          body: JSON.stringify({
            ref: BRANCH,
            inputs: {
              video_subject: topic,
              video_script: script,
              video_terms: keywords,
              voice_name: VOICE
            }
          })
        }
      );

      if (response.status !== 204) {
        const detail = (await response.text()).slice(0, 400);
        return reply({ error: "GitHub workflow dispatch failed", detail }, 502);
      }
      return reply({ success: true, message: "Reel generation started" }, 202);
    } catch (error) {
      return reply({ error: String(error.message || error) }, 500);
    }
  }
};

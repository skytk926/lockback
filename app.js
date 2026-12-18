const SITE_BASE = new URL("./", document.currentScript.src);
const RAW_BASE = "https://raw.githubusercontent.com/skytk926/lockback/main/";

function esc(s) {
  return String(s).replace(/[&<>"']/g, c => ({
    "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"
  }[c]));
}

function md(source) {
  const lines = esc(source).replace(/&lt;ruby&gt;(.*?)&lt;rt&gt;(.*?)&lt;\\/rt&gt;&lt;\\/ruby&gt;/g, "<ruby>$1<rt>$2</rt></ruby>").replace(/\r/g, "").split("\n");
  const out = [];
  let inList = false;
  for (const line of lines) {
    if (/^[-*] /.test(line)) {
      if (!inList) { out.push("<ul>"); inList = true; }
      out.push("<li>" + line.slice(2).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>") + "</li>");
      continue;
    }
    if (inList) { out.push("</ul>"); inList = false; }
    if (!line.trim()) continue;
    if (line.startsWith("### ")) out.push("<h3>" + line.slice(4) + "</h3>");
    else if (line.startsWith("## ")) out.push("<h2>" + line.slice(3) + "</h2>");
    else if (line.startsWith("# ")) out.push("<h1>" + line.slice(2) + "</h1>");
    else out.push("<p>" + line.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>").replace(/\*(.+?)\*/g, "<em>$1</em>") + "</p>");
  }
  if (inList) out.push("</ul>");
  return out.join("\n");
}

async function fetchTextWithFallback(path) {
  const pageUrl = new URL(path, SITE_BASE);
  try {
    const response = await fetch(pageUrl.href, { cache: "no-store" });
    if (response.ok) return await response.text();
    throw new Error("网页文件返回 HTTP " + response.status);
  } catch (pageError) {
    const rawUrl = RAW_BASE + path.replace(/^\/+/, "");
    try {
      const response = await fetch(rawUrl, { cache: "no-store" });
      if (!response.ok) throw new Error("GitHub 文件返回 HTTP " + response.status);
      return await response.text();
    } catch (rawError) {
      throw new Error("读取失败。网页地址：" + pageError.message + "；GitHub 源文件：" + rawError.message);
    }
  }
}

async function openArticle(path) {
  const view = document.getElementById("article-view");
  view.hidden = false;
  view.innerHTML = "<p>正在打开文章……</p>";
  view.scrollIntoView({ behavior: "smooth", block: "start" });
  try {
    const safePath = path.split("/").map(encodeURIComponent).join("/");
    const content = await fetchTextWithFallback("articles/" + safePath);
    view.innerHTML = md(content);
  } catch (error) {
    view.textContent = error.message;
  }
}

async function loadArticles() {
  const list = document.getElementById("article-list");
  try {
    const raw = await fetchTextWithFallback("articles/index.json");
    const articles = JSON.parse(raw);
    if (!articles.length) {
      list.innerHTML = '<p class="hint">目前还没有文章。</p>';
      return;
    }
    list.innerHTML = articles.map(article =>
      '<a class="article-link" href="#article-view" data-path="' + esc(article.path) + '">' +
      '<strong>' + esc(article.title) + '</strong>' +
      '<span>' + esc(article.date) + '　阅读 →</span></a>'
    ).join("");
    list.querySelectorAll("[data-path]").forEach(link => {
      link.addEventListener("click", event => {
        event.preventDefault();
        openArticle(link.dataset.path);
      });
    });
  } catch (error) {
    list.textContent = error.message;
  }
}

loadArticles();
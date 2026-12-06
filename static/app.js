"use strict";
let state = { tasks: [], csrf: "", mode: "rules" },
  filter = "todo",
  busy = false;
const $ = (s) => document.querySelector(s);
function node(tag, text, cls) {
  const n = document.createElement(tag);
  if (text !== undefined) n.textContent = text;
  if (cls) n.className = cls;
  return n;
}
function toast(text) {
  $("#toast").textContent = text;
  $("#toast").hidden = false;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => ($("#toast").hidden = true), 4500);
}
async function api(path, body) {
  const r = await fetch(
    "/api/" + path,
    body
      ? {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-CSRF-Token": state.csrf,
          },
          body: JSON.stringify(body),
        }
      : {},
  );
  const data = await r.json();
  if (!r.ok) throw Error(data.error || "请求失败");
  return data;
}
async function refresh() {
  state = await api("state");
  $("#today").textContent = state.overview.date.replaceAll("-", " / ");
  for (const [id, key] of [
    ["todo-count", "todo"],
    ["done-count", "done"],
    ["overdue-count", "overdue"],
    ["today-count", "today"],
  ])
    $("#" + id).textContent = state.overview[key];
  $("#mode").textContent =
    state.mode === "model" ? "模型工具调用模式" : "规则演示模式 · 未接入大模型";
  render();
}
function render() {
  const list = $("#task-list");
  list.replaceChildren();
  const q = $("#search").value.trim().toLowerCase();
  const tasks = state.tasks.filter(
    (t) =>
      (filter === "all" || t.status === filter) &&
      `${t.title} ${t.course}`.toLowerCase().includes(q),
  );
  if (!tasks.length) {
    const empty = node("div", undefined, "empty");
    empty.append(
      node("span", "序"),
      node("strong", q ? "没有找到匹配任务" : "这里还很清爽"),
      node(
        "p",
        q ? "换个关键词试试。" : "点击“新增作业”，记录下一件要做的事。",
      ),
    );
    list.append(empty);
    return;
  }
  for (const t of tasks) {
    const row = node("article", undefined, "task " + t.status);
    const check = node("button", t.status === "done" ? "✓" : "", "task-check");
    check.setAttribute(
      "aria-label",
      t.status === "done" ? `${t.title}已完成` : `完成任务${t.id}：${t.title}`,
    );
    check.disabled = t.status === "done";
    check.onclick = () => proposalRequest("complete", { task_id: t.id });
    const content = node("div", undefined, "task-content");
    content.append(node("h3", t.title));
    const meta = node("div", undefined, "task-meta");
    meta.append(node("span", `#${t.id}`));
    if (t.course) meta.append(node("span", t.course, "tag"));
    const due = node("button", t.due || "设置截止日期", "date-button");
    if (t.status === "todo" && t.due && t.due < state.overview.date)
      due.classList.add("overdue");
    due.setAttribute("aria-label", `调整任务${t.id}截止日期`);
    due.onclick = () => reschedule(t);
    meta.append(due);
    content.append(meta);
    if (t.notes) content.append(node("div", t.notes, "task-notes"));
    row.append(check, content);
    list.append(row);
  }
}
function reschedule(task) {
  const dialog = $("#task-dialog");
  const form = $("#task-form");
  form.reset();
  form.elements.title.value = task.title;
  form.elements.title.disabled = true;
  form.elements.course.value = task.course;
  form.elements.course.disabled = true;
  form.elements.notes.value = task.notes;
  form.elements.notes.disabled = true;
  form.elements.due.value = task.due || "";
  form.dataset.reschedule = task.id;
  dialog.showModal();
}
async function proposalRequest(action, payload) {
  try {
    const p = await api("propose", { action, payload });
    showProposal(p);
    $("#proposals").scrollIntoView({ behavior: "smooth", block: "nearest" });
  } catch (e) {
    toast(e.message);
  }
}
function showProposal(p) {
  const card = node("section", undefined, "proposal");
  card.append(node("h3", p.label + " · 待确认"));
  const labels = {
    title: "标题",
    course: "课程",
    due: "截止日期",
    notes: "说明",
    task_id: "任务编号",
  };
  card.append(
    node(
      "pre",
      Object.entries(p.payload)
        .filter(([, v]) => v !== "" && v !== null)
        .map(([k, v]) => `${labels[k] || k}：${v}`)
        .join("\n"),
    ),
  );
  card.append(node("div", "确认单10分钟内有效。", "hint"));
  const actions = node("div", undefined, "actions");
  const confirm = node("button", "确认保存", "primary"),
    cancel = node("button", "取消", "secondary");
  cancel.onclick = () => {
    card.remove();
    toast("已取消，任务未修改");
  };
  confirm.onclick = async () => {
    confirm.disabled = true;
    try {
      await api("confirm", { token: p.token });
      card.remove();
      await refresh();
      toast("已保存，操作记录已更新");
    } catch (e) {
      confirm.disabled = false;
      toast(e.message);
    }
  };
  actions.append(confirm, cancel);
  card.append(actions);
  $("#proposals").append(card);
}
function message(text, role) {
  const m = node("div", text, "message " + role);
  $("#chat-history").append(m);
  $("#chat-history").scrollTop = $("#chat-history").scrollHeight;
}
$("#add-button").onclick = () => {
  const f = $("#task-form");
  f.reset();
  delete f.dataset.reschedule;
  for (const el of f.elements) el.disabled = false;
  $("#task-dialog").showModal();
};
$("#close-form").onclick = () => $("#task-dialog").close();
$("#close-audit").onclick = () => $("#audit-dialog").close();
$("#task-form").onsubmit = async (e) => {
  e.preventDefault();
  const form = e.currentTarget;
  const payload = Object.fromEntries(new FormData(form));
  const id = form.dataset.reschedule;
  try {
    const p = await api(
      "propose",
      id
        ? {
            action: "reschedule",
            payload: { task_id: Number(id), due: payload.due || null },
          }
        : { action: "add", payload },
    );
    $("#task-dialog").close();
    showProposal(p);
  } catch (err) {
    toast(err.message);
  }
};
$("#chat-form").onsubmit = async (e) => {
  e.preventDefault();
  if (busy) return;
  const input = $("#chat-input"),
    text = input.value.trim();
  if (!text) return;
  busy = true;
  $("#send-button").disabled = true;
  input.value = "";
  message(text, "user");
  try {
    const result = await api("chat", { message: text });
    message(result.reply, "assistant");
    if (result.trace.length)
      $("#chat-history").append(
        node(
          "div",
          "调用：" + result.trace.map((t) => t.tool).join(" → "),
          "trace",
        ),
      );
    for (const p of result.proposals) showProposal(p);
    await refresh();
  } catch (err) {
    message(err.message, "assistant");
  } finally {
    busy = false;
    $("#send-button").disabled = false;
  }
};
document.querySelectorAll("[data-filter]").forEach(
  (b) =>
    (b.onclick = () => {
      filter = b.dataset.filter;
      document.querySelectorAll("[data-filter]").forEach((x) => {
        x.classList.toggle("selected", x === b);
        x.setAttribute("aria-pressed", String(x === b));
      });
      render();
    }),
);
$("#search").oninput = render;
$("#audit-button").onclick = async () => {
  try {
    const rows = await api("audit");
    const out = $("#audit-list");
    out.replaceChildren();
    if (!rows.length) out.append(node("p", "暂无修改记录。", "hint"));
    for (const row of rows) {
      const item = node(
        "div",
        `${{ add: "新增", complete: "完成", reschedule: "调整日期" }[row.action] || row.action} · 任务 #${row.task_id}`,
        "audit-item",
      );
      item.append(
        node(
          "small",
          new Date(row.created_at).toLocaleString("zh-CN", {
            timeZone: "Asia/Shanghai",
          }),
        ),
      );
      out.append(item);
    }
    $("#audit-dialog").showModal();
  } catch (e) {
    toast(e.message);
  }
};
$("#model-config-button").onclick = () => $("#model-dialog").showModal();
$("#close-model").onclick = () => {
  $("#model-key").value = "";
  $("#model-dialog").close();
};
$("#model-form").onsubmit = async (event) => {
  event.preventDefault();
  const input = $("#model-key");
  const submit = event.currentTarget.querySelector('button[type="submit"]');
  submit.disabled = true;
  try {
    await api("configure-deepseek", { key: input.value });
    input.value = "";
    $("#model-dialog").close();
    await refresh();
    toast("已配置。发送一条消息，检查 DeepSeek 是否可用。");
  } catch (error) {
    input.value = "";
    toast(error.message);
  } finally {
    submit.disabled = false;
  }
};
refresh()
  .then(() => {
    for (const m of state.history) message(m.content, m.role);
  })
  .catch((e) => toast("连接失败：" + e.message));

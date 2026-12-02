//! Sinh `script.json` + `storyboard.json` từ một câu chủ đề.
//!
//! App chưa gọi LLM, nên phần "viết kịch bản" ở đây là **khuôn dựng tất định**:
//! cùng một chủ đề luôn ra cùng một kịch bản, đủ để dây chuyền Python chạy thật
//! (voiceover → mix → cards → lint → render → qa).
//!
//! Hai file sinh ra bám đúng schema đã đối chiếu với code Python:
//! - `script.json`  → `build_voiceover.py` (`voice`, `pauses`, `lead`, `tail`, `sentences[]`)
//! - `storyboard.json` → `cards.py build` (`style`, `theme`, `beats[]`, `from` 1-based trỏ vào
//!   `timing.sentences`).
//!
//! Quiz đáp án dồn về bản nháp; muốn video hay hơn thì sửa lại `script.json` rồi chạy lại bước
//! voiceover — dây chuyền không phân biệt kịch bản do app soạn hay do người viết.

use std::path::{Path, PathBuf};

use serde::{Deserialize, Serialize};

/// Nhịp nghỉ mặc định — trùng `DEFAULT_PAUSES` của `build_voiceover.py`.
pub const DEFAULT_PAUSES: (&str, f64, f64, f64) = ("sentence", 0.7, 1.3, 1.5);
pub const LEAD: f64 = 0.5;
pub const TAIL: f64 = 1.5;

/// Số câu dựng cho mỗi mốc thời lượng (giọng đọc tiếng Việt ~2,6 từ/giây, câu 8–16 từ).
const SENTENCES_PER_MINUTE: f64 = 13.0;

// ───────────────────────────── kiểu dữ liệu ─────────────────────────────

/// Một câu thoại trong `script.json`.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
pub struct ScriptSentence {
    pub text: String,
    /// `sentence` | `scene` | `question` (khoảng lặng **sau** câu này).
    pub pause: String,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
pub struct ScriptFile {
    pub voice: String,
    pub pauses: Pauses,
    pub lead: f64,
    pub tail: f64,
    pub sentences: Vec<ScriptSentence>,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
pub struct Pauses {
    pub sentence: f64,
    pub scene: f64,
    pub question: f64,
}

impl Default for Pauses {
    fn default() -> Self {
        let (_, s, c, q) = DEFAULT_PAUSES;
        Self {
            sentence: s,
            scene: c,
            question: q,
        }
    }
}

/// Beat của `storyboard.json`. Giữ dạng `serde_json::Value` cho `slots`/`images` để
/// không phải khai báo lại toàn bộ slot của 114 card.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
pub struct Beat {
    pub card: String,
    /// Câu bắt đầu beat (1-based, trỏ vào `timing.sentences`).
    pub from: usize,
    /// Câu kết thúc beat (1-based, tính cả câu này).
    pub to: usize,
    #[serde(default, skip_serializing_if = "serde_json::Map::is_empty")]
    pub slots: serde_json::Map<String, serde_json::Value>,
    #[serde(default, skip_serializing_if = "serde_json::Map::is_empty")]
    pub images: serde_json::Map<String, serde_json::Value>,
    #[serde(default, skip_serializing_if = "serde_json::Map::is_empty")]
    pub config: serde_json::Map<String, serde_json::Value>,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
pub struct Storyboard {
    pub style: String,
    pub theme: String,
    pub lang: String,
    pub beats: Vec<Beat>,
}

/// Kết quả soạn thảo trả về UI.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Draft {
    pub script: ScriptFile,
    pub storyboard: Storyboard,
    pub title: String,
    pub seconds: u32,
    pub notes: Vec<String>,
}

/// Dự án đã dọn sạch trước khi dựng lại.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Cleaned {
    pub kept: Vec<String>,
    pub removed: Vec<String>,
}

// ───────────────────────────── tiện ích chuỗi ─────────────────────────────

/// Câu hoàn chỉnh: viết hoa chữ đầu, thêm dấu chấm nếu thiếu.
fn finish(s: &str) -> String {
    let s = s.trim().trim_matches(',').trim();
    if s.is_empty() {
        return String::new();
    }
    let mut chars = s.chars();
    let first = chars.next().unwrap().to_uppercase().to_string();
    let mut out = format!("{first}{}", chars.as_str());
    // Bỏ dấu câu cuối sẵn có rồi thêm đúng một dấu, tránh "??" hay "..".
    let mut q = false;
    while let Some(c) = out.chars().last() {
        if matches!(c, '.' | '?' | '!' | '…') {
            q |= c == '?';
            out.pop();
        } else {
            break;
        }
    }
    out.push(if q { '?' } else { '.' });
    out
}

/// Cắt theo số ký tự (giới hạn thật của slot trong card herk), thêm "…" nếu bị cắt.
pub fn clamp_chars(s: &str, max: usize) -> String {
    let s = s.trim();
    if s.chars().count() <= max {
        return s.to_string();
    }
    let cut: String = s.chars().take(max.saturating_sub(1)).collect();
    // Cắt ở ranh giới từ nếu còn đủ dài, tránh chữ cụt giữa từ.
    let cut = match cut.rfind(' ') {
        Some(i) if i >= max / 2 => cut[..i].to_string(),
        _ => cut,
    };
    format!("{}…", cut.trim_end_matches(['.', ',', ';', ':']))
}

/// Cắt gọn theo số từ (giữ nguyên dấu câu đã có).
pub fn clamp_words(s: &str, max: usize) -> String {
    let words: Vec<&str> = s.split_whitespace().collect();
    if words.len() <= max {
        return s.trim().to_string();
    }
    let joined = words[..max].join(" ");
    format!("{}…", joined.trim_end_matches(['.', ',', ';', ':']))
}

/// `"a-b_c"` → `"A b c"` — lấy tiêu đề đọc được từ slug/chủ đề.
pub fn humanize(slug: &str) -> String {
    let s = slug.replace(['-', '_'], " ");
    let mut c = s.trim().chars();
    match c.next() {
        Some(f) => format!("{}{}", f.to_uppercase(), c.as_str()),
        None => String::new(),
    }
}

/// Cắt câu dài thành nhiều câu đọc được.
///
/// Chỉ cắt ở dấu phẩy / chấm phẩy **khi mệnh đề hai bên đã đủ dài** (≥5 từ). Nhờ vậy
/// "Điểm thứ nhất, ..." hay "Vì sao X, ..." giữ nguyên một câu thay vì vỡ thành
/// "Điểm thứ nhất." + câu cụt.
pub fn make_readable(text: &str) -> Vec<String> {
    const MAX_WORDS: usize = 18;
    const MIN_CLAUSE: usize = 5;
    if text.split_whitespace().count() <= MAX_WORDS {
        return vec![text.to_string()];
    }

    // Gom các mệnh đề lại sao cho mỗi mảnh không vượt MAX_WORDS.
    let mut parts: Vec<String> = Vec::new();
    let mut buf: Vec<String> = Vec::new();
    let mut buf_words = 0usize;
    for raw in text.split([',', ';', '–', '—']) {
        let clause = raw.trim();
        if clause.is_empty() {
            continue;
        }
        let w = clause.split_whitespace().count();
        if buf_words > 0 && buf_words + w > MAX_WORDS {
            parts.push(buf.join(", "));
            buf.clear();
            buf_words = 0;
        }
        buf.push(clause.to_string());
        buf_words += w;
    }
    if !buf.is_empty() {
        parts.push(buf.join(", "));
    }

    // Mảnh nào còn quá ngắn thì gộp vào mảnh trước cho khỏi cụt lủn.
    let mut out: Vec<String> = Vec::new();
    for p in parts {
        let w = p.split_whitespace().count();
        match out.last_mut() {
            Some(prev) if w < MIN_CLAUSE => {
                prev.push_str(", ");
                prev.push_str(&p);
            }
            _ => out.push(p),
        }
    }
    out
}


/// Giới hạn ký tự thật của từng slot, lấy từ `cards.py list` (slot `text≤N`).
/// Dùng chung cho `build_beat` (cắt) và test (kiểm) để không lệch nhau.
pub fn slot_limit(card: &str, slot: &str) -> usize {
    match (card, slot) {
        (c, "source") => {
            let _ = c;
            28
        }
        ("vox-explainer.t1.overview.numbered-list", "title")
        | ("vox-explainer.t1.overview.card-deck", "title")
        | ("vox-explainer.t1.overview.stepper", "title") => 24,
        ("vox-explainer.t1.overview.numbered-list", "intro") => 78,
        ("vox-explainer.t1.overview.card-deck", "intro") => 68,
        ("vox-explainer.t1.overview.numbered-list", "sub1")
        | ("vox-explainer.t1.overview.numbered-list", "sub2")
        | ("vox-explainer.t1.overview.numbered-list", "sub3")
        | ("vox-explainer.t1.overview.numbered-list", "sub4") => 44,
        ("vox-explainer.t1.overview.numbered-list", t) if t.starts_with("topic") => 24,
        ("vox-explainer.t1.overview.card-deck", t) if t.starts_with("card") => 20,
        ("vox-explainer.t1.stat.giant-left", "kicker") => 24,
        ("vox-explainer.t1.stat.giant-left", "stat") => 4,
        ("vox-explainer.t1.stat.giant-left", "unit") => 10,
        ("vox-explainer.t1.stat.giant-left", "label") => 54,
        ("vox-explainer.t1.section.indexcard", "tab") => 10,
        ("vox-explainer.t1.section.indexcard", "code") => 16,
        ("vox-explainer.t1.section.indexcard", "title") => 28,
        ("vox-explainer.t1.section.indexcard", "sub") => 60,
        ("vox-explainer.t1.stat.timeline-point", "kicker") => 24,
        ("vox-explainer.t1.stat.timeline-point", "stat") => 6,
        ("vox-explainer.t1.stat.timeline-point", "axisStart")
        | ("vox-explainer.t1.stat.timeline-point", "axisEnd") => 8,
        ("vox-explainer.t1.stat.timeline-point", "pointLabel") => 11,
        ("vox-explainer.t1.stat.timeline-point", "label") => 54,
        ("vox-explainer.t1.section.cutout", "kicker") => 18,
        ("vox-explainer.t1.section.cutout", "headline") => 46,
        ("vox-explainer.t1.section.cutout", "wordmark") => 6,
        ("vox-explainer.t1.overview.stepper", "intro") => 70,
        ("vox-explainer.t1.overview.stepper", t) if t.starts_with("step") => 20,
        ("vox-explainer.t1.section.bracket", "kicker") => 18,
        ("vox-explainer.t1.section.bracket", "headline") => 28,
        ("vox-explainer.t1.section.highlight", "kicker") => 18,
        ("vox-explainer.t1.section.highlight", "pre") => 28,
        ("vox-explainer.t1.section.highlight", "key") => 16,
        ("vox-explainer.t1.section.highlight", "post") => 10,
        ("vox-explainer.t1.section.tornstrip", "kicker") => 22,
        ("vox-explainer.t1.section.tornstrip", "headline") => 38,
        ("vox-explainer.t1.section.classified", "filed") => 12,
        ("vox-explainer.t1.section.classified", "title") => 34,
        ("vox-explainer.t1.section.classified", "stamp") => 12,
        ("vox-explainer.t1.section.classified", "substamp") => 12,
        ("vox-explainer.t1.section.classified", "note") => 12,
        ("vox-explainer.t1.section.fullbleed", "kicker") => 20,
        ("vox-explainer.t1.section.fullbleed", "headline") => 38,
        ("vox-explainer.t1.stat.over-photo", "kicker") => 20,
        ("vox-explainer.t1.stat.over-photo", "stat") => 6,
        ("vox-explainer.t1.stat.over-photo", "label") => 54,
        ("vox-explainer.t1.section.markerbox", "kicker") => 26,
        ("vox-explainer.t1.section.markerbox", "badge") => 8,
        ("vox-explainer.t1.section.markerbox", t) if t.starts_with("line") => 12,
        ("vox-explainer.t1.section.numeral", "number") => 2,
        ("vox-explainer.t1.section.numeral", "kicker") => 20,
        ("vox-explainer.t1.section.numeral", "headline") => 40,
        ("vox-explainer.t1.section.stacked", "line1") => 16,
        ("vox-explainer.t1.section.stacked", "line2") => 14,
        ("vox-explainer.t1.section.stacked", "keyword") => 6,
        (_, "headline") => 34,
        _ => 60,
    }
}

// ───────────────────────────── soạn kịch bản ─────────────────────────────

/// Số câu cho thời lượng mục tiêu. Kẹp trong 4..=26 để video không quá ngắn/dài.
pub fn sentence_count(seconds: u32) -> usize {
    let n = (seconds as f64 / 60.0 * SENTENCES_PER_MINUTE).round() as i64;
    n.clamp(4, 26) as usize
}

/// Các "nhịp" của một video giải thích: mở → bối cảnh → luận điểm → chốt.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Role {
    Hook,
    Context,
    Point(usize),
    Turn,
    Kicker,
}

fn roles_for(n: usize) -> Vec<Role> {
    if n < 4 {
        return vec![Role::Hook, Role::Context, Role::Kicker];
    }
    let mut out = vec![Role::Hook];
    let mid = n.saturating_sub(3);
    let mut point = 0usize;
    for i in 0..mid {
        // Cứ ~5 câu lại chèn một câu "Turn" để đổi nhịp.
        if i > 0 && i % 5 == 0 {
            out.push(Role::Turn);
        } else {
            out.push(Role::Point(point));
            point += 1;
        }
    }
    out.push(Role::Context);
    out.push(Role::Kicker);
    out.truncate(n);
    out
}

/// Soạn `script.json` + `storyboard.json` từ chủ đề.
///
/// `topic` là câu người dùng gõ; `slug` dùng cho seed chống lặp; `seconds` là thời lượng
/// mục tiêu; `voice` và `theme` rỗng thì lấy mặc định (Hải Đăng / vox-yellow).
pub fn draft(topic: &str, slug: &str, seconds: u32, voice: &str, theme: &str) -> Draft {
    let topic = topic.trim();
    let title = if topic.is_empty() {
        humanize(slug)
    } else {
        clamp_words(topic, 22)
    };
    let voice = if voice.trim().is_empty() {
        "Hải Đăng".to_string()
    } else {
        voice.trim().to_string()
    };
    let theme = if theme.trim().is_empty() {
        "vox-yellow".to_string()
    } else {
        theme.trim().to_string()
    };

    let mut notes = Vec::new();
    let n = sentence_count(seconds);
    let roles = roles_for(n);
    let core = clamp_words(topic.trim_end_matches(['.', '?', '!']), 18);
    // Chủ đề dạng câu hỏi ("Vì sao…", "Tại sao…") thì hook phải giữ nguyên dấu hỏi,
    // còn các câu sau đọc như mệnh đề ("câu chuyện …") cho khỏi lặp từ hỏi.
    let asked = core.starts_with("vì sao")
        || core.starts_with("Vì sao")
        || core.starts_with("tại sao")
        || core.starts_with("Tại sao")
        || core.starts_with("liệu ")
        || core.starts_with("Liệu ");
    let subj = if asked {
        // "Vì sao giá vàng lập đỉnh" → "giá vàng lập đỉnh"
        let lower = core.to_lowercase();
        let rest = ["vì sao ", "tại sao ", "liệu "]
            .iter()
            .find_map(|p| lower.strip_prefix(p).map(|r| r.to_string()))
            .unwrap_or_else(|| core.clone());
        rest.trim().to_string()
    } else {
        core.clone()
    };

    let phase: usize = slug.bytes().map(|b| b as usize).sum::<usize>() % 6;
    let mut sentences: Vec<ScriptSentence> = Vec::new();
    for (i, role) in roles.iter().enumerate() {
        let raw = match role {
            Role::Hook if asked => format!("{}", core.trim_end_matches(['.', '?'])),
            Role::Hook => format!("{core} — và đây là điều đáng chú ý nhất"),
            Role::Context => format!("Đây là bối cảnh phía sau {subj}"),
            // Xen kẽ câu có nêu chủ đề và câu nói tiếp ý trước ("điều này", "nó")
            // để giọng đọc không lặp một cụm từ 6–7 lần trong video.
            // Chu kỳ 6 câu + lệch pha theo slug ⇒ 2 video khác nhau không cùng thứ tự câu.
            Role::Point(k) => match (*k + phase) % 6 {
                0 => format!(
                    "{subj} đang tác động trực tiếp tới những người trong cuộc, và tác động đó không hề nhẹ"
                ),
                1 => "Cái giá phải trả lớn hơn nhiều so với những gì người ta vẫn tưởng".to_string(),
                2 => "Điều này đang thay đổi cách các bên ra quyết định, từ rất sớm".to_string(),
                3 => format!("Dữ liệu quanh {subj} cho thấy xu hướng đã rất rõ"),
                4 => "Và phía sau những con số ấy là cả một chuỗi quyết định liên tiếp".to_string(),
                _ => "Câu chuyện này còn dài, và phần đáng chú ý nhất vẫn ở phía trước".to_string(),
            },
            Role::Turn => "Nhưng có một chi tiết mà ít ai để ý, và nó nằm ở phía sau".to_string(),
            Role::Kicker => format!("Vậy {subj} sẽ đi về đâu trong thời gian tới"),
        };
        let is_last = i + 1 == roles.len();
        // Kicker luôn là câu hỏi kể cả khi mẫu câu không gõ sẵn dấu '?'.
        let is_question = matches!(role, Role::Kicker) || raw.trim_end().ends_with('?');
        for (j, part) in make_readable(&raw).into_iter().enumerate() {
            let text = if is_question {
                let s = finish(&part);
                let s = s.trim_end_matches('.').to_string();
                format!("{}?", s.trim_end_matches('?'))
            } else {
                finish(&part)
            };
            // Khoảng lặng: câu hỏi → "question"; câu cuối beat/cuối video → "scene".
            let pause = if text.ends_with('?') {
                "question"
            } else if is_last || j > 0 && j % 3 == 0 {
                "scene"
            } else {
                "sentence"
            };
            sentences.push(ScriptSentence {
                text,
                pause: pause.to_string(),
            });
        }
    }

    if sentences.len() < 4 {
        notes.push("Chủ đề quá ngắn nên kịch bản chỉ có vài câu; nên gõ rõ hơn để video đủ nội dung.".to_string());
    }
    notes.push(
        "Kịch bản do app soạn theo khuôn tất định: sửa script.json (hoặc cắm LLM) rồi chạy lại bước voiceover là được."
            .to_string(),
    );

    let script = ScriptFile {
        voice: voice.clone(),
        pauses: Pauses::default(),
        lead: LEAD,
        tail: TAIL,
        sentences,
    };
    let storyboard = plan_beats(&script.sentences, slug, &theme, &title, &[]);

    Draft {
        script,
        storyboard,
        title,
        seconds,
        notes,
    }
}

// ───────────────────────────── chia beat ─────────────────────────────

/// Gom câu thành 1–3 câu/beat rồi gán card theo *intent* của beat đầu tiên.
///
/// Quy tắc gán card bám đúng luật cứng của `explained-vox-cards/SKILL.md`: beat đầu là
/// hook, beat có câu hỏi là `question`, beat cuối là `outro`, còn lại xoay vòng để **không
/// beat nào trùng card beat trước**.
/// Một "nấc" trong bảng card: card + hình học (để không beat nào liền kề trùng bố cục)
/// + hàm dựng slot.
pub struct CardPick {
    pub id: &'static str,
    pub geo: &'static str,
}

/// Bảng card theo *intent* của beat. Mỗi dòng dùng hình học bố cục khác nhau để
/// Variety Audit của `cards.py` không phàn nàn "2 beat liền kề cùng hình học".
///
/// Tham chiếu: `explained-vox-cards/SKILL.md` (luật cứng chống lối mòn) và danh sách
/// slot thật in ra từ `cards.py list`.
pub const HOOKS: &[CardPick] = &[
    CardPick { id: "vox-explainer.t1.section.fullbleed", geo: "fullbleed" },
    CardPick { id: "vox-explainer.t1.stat.over-photo", geo: "fullbleed" },
    CardPick { id: "vox-explainer.t1.section.markerbox", geo: "centered-typo" },
    CardPick { id: "vox-explainer.t1.section.numeral", geo: "other" },
];
pub const POINTS: &[CardPick] = &[
    CardPick { id: "vox-explainer.t1.overview.numbered-list", geo: "rows" },
    CardPick { id: "vox-explainer.t1.overview.card-deck", geo: "grid-tiles" },
    CardPick { id: "vox-explainer.t1.stat.giant-left", geo: "stat-hero" },
    CardPick { id: "vox-explainer.t1.section.indexcard", geo: "document" },
    CardPick { id: "vox-explainer.t1.stat.timeline-point", geo: "timeline" },
    CardPick { id: "vox-explainer.t1.overview.stepper", geo: "timeline" },
    CardPick { id: "vox-explainer.t1.section.cutout", geo: "split-lr" },
];
pub const QUESTIONS: &[CardPick] = &[
    CardPick { id: "vox-explainer.t1.section.bracket", geo: "centered-typo" },
    CardPick { id: "vox-explainer.t1.section.highlight", geo: "centered-typo" },
    CardPick { id: "vox-explainer.t1.section.tornstrip", geo: "centered-typo" },
    // Dự phòng khi beat trước đã là centered-typo (vd. ngay sau outro/hook).
    CardPick { id: "vox-explainer.t1.section.cutout", geo: "split-lr" },
];
pub const OUTROS: &[CardPick] = &[
    CardPick { id: "vox-explainer.t1.section.stacked", geo: "centered-typo" },
    CardPick { id: "vox-explainer.t1.section.classified", geo: "document" },
    CardPick { id: "vox-explainer.t1.section.tornstrip", geo: "centered-typo" },
];
pub const TURNS: &[CardPick] = &[
    CardPick { id: "vox-explainer.t1.overview.stepper", geo: "timeline" },
    CardPick { id: "vox-explainer.t1.section.classified", geo: "document" },
];

fn phase_of(seed: &str, salt: usize) -> usize {
    seed.bytes().map(|b| b as usize).sum::<usize>() + salt
}

/// Chọn card trong bảng, ưu tiên: chưa dùng → khác hình học beat trước.
///
/// Hai lượt: (1) chưa dùng **và** khác hình học, (2) bỏ ràng buộc "chưa dùng" nhưng vẫn
/// phải khác hình học. Không bao giờ trả card trùng hình học khi bảng còn lựa khác.
fn choose(pool: &'static [CardPick], used: &[&'static str], prev_geo: &str, phase: usize) -> CardPick {
    let n = pool.len();
    for strict in [true, false] {
        for k in 0..n {
            let c = &pool[(phase + k) % n];
            let fresh = !used.contains(&c.id);
            if c.geo != prev_geo && (fresh || !strict) {
                return CardPick { id: c.id, geo: c.geo };
            }
        }
    }
    // Bảng chỉ còn một hình học: đành chấp nhận (không xảy ra với bảng hiện tại).
    let c = &pool[phase % n];
    CardPick { id: c.id, geo: c.geo }
}

/// Gom câu thành 1–2 câu/beat rồi gán card theo intent của beat.
///
/// Beat giữ **1–2 câu** để độ dài rơi vào 6–9 s — đúng khung thiết kế của card
/// (5–8 s). Beat 3 câu sẽ dài 12–14 s và `cards.py` cảnh báo tràn khung.
pub fn plan_beats(
    sentences: &[ScriptSentence],
    seed: &str,
    theme: &str,
    title: &str,
    photos: &[String],
) -> Storyboard {
    // Ước lượng 4,6 s/câu (2,6 từ/giây + 0,7 s nghỉ) để gom beat vừa 8 s.
    let per_beat = 2usize;
    let mut beats: Vec<Beat> = Vec::new();
    let mut used: Vec<&'static str> = Vec::new();
    let mut prev_geo = String::new();
    let mut idx = 0usize;
    let total = sentences.len().max(1);
    let mut i = 0usize;
    let salt = phase_of(seed, 0);

    while i < total {
        let mut count = per_beat.min(total - i);
        // Câu dài có thể đẩy beat lên >11 s. Beat cuối mà còn 2 câu và câu cuối là câu hỏi
        // (thường dài) thì tách ra để beat trước không bị vượt khung thiết kế.
        if i + count >= total && count == 2 {
            let words: usize = sentences[i..i + count]
                .iter()
                .map(|s| s.text.split_whitespace().count())
                .sum();
            if words > 26 {
                count = 1;
            }
        }
        let from = i + 1;
        let to = i + count;
        let last = to >= total;
        i += count;

        let joined: String = sentences[from - 1..to]
            .iter()
            .map(|s| s.text.as_str())
            .collect::<Vec<_>>()
            .join(" ");
        let has_question = sentences[from - 1..to].iter().any(|s| s.text.contains('?'));

        let pool = if idx == 0 {
            HOOKS
        } else if last {
            OUTROS
        } else if has_question {
            QUESTIONS
        } else if idx % 5 == 0 {
            TURNS
        } else {
            POINTS
        };
        let pick = choose(pool, &used, &prev_geo, salt + idx);
        used.push(pick.id);
        prev_geo = pick.geo.to_string();

        let beat = build_beat(pick.id, from, to, &joined, title, idx, photos);
        beats.push(beat);
        idx += 1;
    }

    Storyboard {
        style: "vox-explainer".into(),
        theme: theme.to_string(),
        lang: "vi".into(),
        beats,
    }
}

/// Lấy ảnh xoay vòng trong danh sách ảnh dự án đã có (`assets/img/*.jpg`).
/// Không bịa tên file: ảnh phải tồn tại thì `cards.py` mới không báo thiếu.
fn photo_for(photos: &[String], idx: usize) -> Option<String> {
    if photos.is_empty() {
        return None;
    }
    Some(photos[idx % photos.len()].clone())
}

/// Dựng `slots` đúng tên + giới hạn ký tự của từng card (số liệu lấy từ
/// `cards.py list`). Card lạ thì dùng bộ slot an toàn của `section.stacked`.
fn build_beat(
    card: &str,
    from: usize,
    to: usize,
    joined: &str,
    title: &str,
    idx: usize,
    photos: &[String],
) -> Beat {
    let mut slots = serde_json::Map::new();
    let mut images = serde_json::Map::new();
    let mut config = serde_json::Map::new();
    let short = clamp_words(joined, 12);
    let mid = clamp_words(joined, 18);

    match card {
        "vox-explainer.t1.overview.numbered-list" => {
            slots.insert("title".into(), json(clamp_chars(title, 24)));
            slots.insert("intro".into(), json(clamp_chars(joined, 78)));
            for k in 1..=4 {
                slots.insert(format!("topic{k}"), json(format!("ĐIỂM {k:02}")));
                slots.insert(format!("sub{k}"), json(clamp_chars(&short, 44)));
            }
        }
        "vox-explainer.t1.overview.card-deck" => {
            slots.insert("title".into(), json(clamp_chars(title, 24)));
            slots.insert("intro".into(), json(clamp_chars(joined, 68)));
            for k in 1..=4 {
                slots.insert(format!("card{k}"), json(clamp_chars(&short, 20)));
            }
        }
        "vox-explainer.t1.stat.giant-left" => {
            slots.insert("kicker".into(), json(clamp_chars(&short, 24)));
            slots.insert("stat".into(), json(format!("{:02}", idx + 1)));
            slots.insert("unit".into(), json("ĐIỂM"));
            slots.insert("label".into(), json(clamp_chars(&mid, 54)));
        }
        "vox-explainer.t1.section.indexcard" => {
            slots.insert("tab".into(), json("HỒ SƠ"));
            slots.insert("code".into(), json(format!("M-{:03}", idx + 1)));
            slots.insert("title".into(), json(clamp_chars(title, 28)));
            slots.insert("sub".into(), json(clamp_chars(&mid, 60)));
        }
        "vox-explainer.t1.stat.timeline-point" => {
            slots.insert("kicker".into(), json(clamp_chars(&short, 24)));
            slots.insert("stat".into(), json(format!("{}", from)));
            slots.insert("axisStart".into(), json("BẮT ĐẦU"));
            slots.insert("axisEnd".into(), json("HIỆN TẠI"));
            slots.insert("pointLabel".into(), json("MỐC NÀY"));
            slots.insert("label".into(), json(clamp_chars(&mid, 54)));
        }
        "vox-explainer.t1.section.cutout" => {
            slots.insert("kicker".into(), json(clamp_chars(&short, 18)));
            slots.insert("headline".into(), json(clamp_chars(&mid, 46)));
            slots.insert("wordmark".into(), json("GÓC NHÌN"));
        }
        "vox-explainer.t1.overview.stepper" => {
            slots.insert("title".into(), json(clamp_chars(title, 24)));
            slots.insert("intro".into(), json(clamp_chars(joined, 70)));
            for k in 1..=4 {
                slots.insert(format!("step{k}"), json(clamp_chars(&short, 20)));
            }
        }
        "vox-explainer.t1.section.bracket" => {
            slots.insert("kicker".into(), json("CÂU HỎI MỞ"));
            slots.insert("headline".into(), json(clamp_chars(&mid, 28)));
        }
        "vox-explainer.t1.section.highlight" => {
            slots.insert("kicker".into(), json("ĐIỂM ĐÁNG CHÚ Ý"));
            slots.insert("pre".into(), json(clamp_chars(&short, 28)));
            slots.insert("key".into(), json(clamp_chars(&mid, 16)));
            slots.insert("post".into(), json("."));
        }
        "vox-explainer.t1.section.tornstrip" => {
            slots.insert("kicker".into(), json("TRÍCH DẪN"));
            slots.insert("headline".into(), json(clamp_chars(&mid, 38)));
        }
        "vox-explainer.t1.section.classified" => {
            slots.insert("filed".into(), json("HỒ SƠ MỞ"));
            slots.insert("title".into(), json(clamp_chars(&short, 34)));
            slots.insert("stamp".into(), json("CHỐT"));
            slots.insert("substamp".into(), json(format!("B{:02}", idx + 1)));
            slots.insert("note".into(), json("TƯ LIỆU"));
        }
        "vox-explainer.t1.section.fullbleed" => {
            slots.insert("kicker".into(), json(clamp_chars(&short, 20)));
            slots.insert("headline".into(), json(clamp_chars(title, 38)));
            if let Some(p) = photo_for(photos, idx) {
                images.insert("photo".into(), json(p));
            }
        }
        "vox-explainer.t1.stat.over-photo" => {
            // Card này KHÔNG có slot 'headline' — chỉ kicker/stat/label.
            slots.insert("kicker".into(), json(clamp_chars(&short, 20)));
            slots.insert("stat".into(), json(format!("{:02}", idx + 1)));
            slots.insert("label".into(), json(clamp_chars(&mid, 54)));
            if let Some(p) = photo_for(photos, idx) {
                images.insert("photo".into(), json(p));
            }
        }
        "vox-explainer.t1.section.markerbox" => {
            slots.insert("kicker".into(), json(clamp_chars(&short, 26)));
            let short_title = clamp_words(title, 12);
            let words: Vec<&str> = short_title.split_whitespace().collect();
            for (k, name) in ["line1", "line2", "line3"].iter().enumerate() {
                let chunk = words.iter().skip(k * 4).take(4).cloned().collect::<Vec<_>>().join(" ");
                if !chunk.is_empty() {
                    slots.insert((*name).into(), json(clamp_chars(&chunk, 12)));
                }
            }
            slots.insert("badge".into(), json("GÓC NHÌN"));
        }
        "vox-explainer.t1.section.numeral" => {
            slots.insert("number".into(), json(format!("{:02}", idx + 1)));
            slots.insert("kicker".into(), json(clamp_chars(&short, 20)));
            slots.insert("headline".into(), json(clamp_chars(&mid, 34)));
        }
        _ => {
            // section.stacked
            slots.insert("line1".into(), json(clamp_chars(&short, 16)));
            slots.insert("line2".into(), json(clamp_chars(title, 14)));
            slots.insert("keyword".into(), json("CHỐT"));
        }
    }
    if card.starts_with("vox.custom.") {
        config.insert("variant".into(), json("default"));
    }
    // Ép mọi slot về đúng giới hạn ký tự của card — một chỗ duy nhất, không lệch test.
    for (k, v) in slots.iter_mut() {
        if let Some(text) = v.as_str() {
            *v = json(clamp_chars(text, slot_limit(card, k)));
        }
    }

    Beat {
        card: card.to_string(),
        from,
        to,
        slots,
        images,
        config,
    }
}

fn json(s: impl Into<String>) -> serde_json::Value {
    serde_json::Value::String(s.into())
}

// ───────────────────────────── ghi / đọc ─────────────────────────────

/// Ghi `script.json` + `storyboard.json` vào thư mục dự án.
pub fn write_draft(project: &Path, d: &Draft) -> Result<(PathBuf, PathBuf), String> {
    std::fs::create_dir_all(project).map_err(|e| format!("Không tạo được {}: {e}", project.display()))?;
    let sp = project.join("script.json");
    let bp = project.join("storyboard.json");
    let s = serde_json::to_string_pretty(&d.script).map_err(|e| e.to_string())?;
    let b = serde_json::to_string_pretty(&d.storyboard).map_err(|e| e.to_string())?;
    std::fs::write(&sp, s).map_err(|e| format!("Không ghi được script.json: {e}"))?;
    std::fs::write(&bp, b).map_err(|e| format!("Không ghi được storyboard.json: {e}"))?;
    Ok((sp, bp))
}

/// Đọc lại `script.json` của dự án (nếu có) để UI hiện kịch bản.
pub fn read_script(project: &Path) -> Option<ScriptFile> {
    let raw = std::fs::read_to_string(project.join("script.json")).ok()?;
    serde_json::from_str(&raw).ok()
}

/// Dọn kết quả lần dựng trước để không trộn câu cũ với câu mới.
///
/// Chỉ xoá phần **sinh ra được**: `vo_*.wav`, `vo.wav`, `timing.json`, `mix.wav`,
/// `compositions/`, `index.html`. Giữ `img/`, `maps/`, sfx, font, `meta.json`,
/// `hyperframes.json` để không phải tải lại ảnh/bản đồ.
pub fn clean_generated(project: &Path) -> Cleaned {
    use std::fs;
    let mut kept = Vec::new();
    let mut removed = Vec::new();
    let assets = project.join("assets");
    if assets.is_dir() {
        if let Ok(rd) = fs::read_dir(&assets) {
            for entry in rd.flatten() {
                let name = entry.file_name().to_string_lossy().to_string();
                let p = entry.path();
                let is_vo = name == "vo.wav" || (name.starts_with("vo_") && name.ends_with(".wav"));
                let is_gen = is_vo || name == "timing.json" || name == "mix.wav";
                if !is_gen {
                    kept.push(name);
                    continue;
                }
                if fs::remove_file(&p).is_ok() {
                    removed.push(name);
                }
            }
        }
    }
    let comps = project.join("compositions");
    if comps.is_dir() && fs::remove_dir_all(&comps).is_ok() {
        removed.push("compositions/".into());
    }
    let idx = project.join("index.html");
    if idx.is_file() && fs::remove_file(&idx).is_ok() {
        removed.push("index.html".into());
    }
    Cleaned { kept, removed }
}

/// Ước tính độ dài video sau khi đọc `timing.json`: chỉ dùng cho test/thông báo.
pub fn estimate_seconds(sentences: &[ScriptSentence]) -> f64 {
    let p = Pauses::default();
    let mut t = LEAD;
    for s in sentences {
        // 2,6 từ/giây là tốc độ đọc tiếng Việt của VieNeu khi để mặc định.
        let words = s.text.split_whitespace().count() as f64;
        t += words / 2.6;
        t += match s.pause.as_str() {
            "scene" => p.scene,
            "question" => p.question,
            _ => p.sentence,
        };
    }
    t + TAIL
}

#!/usr/bin/env python
"""Remove bottom subtitles and improve word-by-word timing/fade above Bugor."""
from pathlib import Path
from datetime import datetime
import hashlib
import re
import subprocess
import tarfile

root = Path.cwd()
target = root / "index.html"
if not target.is_file() or not (root / "main.py").is_file():
    raise SystemExit("Открой Termux в папке ~/ai_stream. Файлы проекта не найдены.")

source = target.read_text(encoding="utf-8")
marker = "/* HEAD SUBTITLE SYNC FIX */"
if marker in source:
    print("Исправление субтитров уже установлено. Повторно ничего не меняю.")
    raise SystemExit(0)

if 'id="full-subtitles"' not in source and "full-subtitles" not in source:
    raise SystemExit("Не найдена нижняя плашка full-subtitles. Файл не изменён.")
if 'id="subtitle-words"' not in source or "function showWordSubtitles(" not in source:
    raise SystemExit("Не найдена существующая плашка над головой. Файл не изменён.")

stamp = datetime.now().astimezone().strftime("%Y%m%d_%H%M%S")
backup = Path.home() / f"ai_stream_before_head_subtitle_sync_{stamp}.tar.gz"
with tarfile.open(backup, "x:gz") as archive:
    archive.add(target, arcname="index.html")
digest = hashlib.sha256(backup.read_bytes()).hexdigest()
branch = subprocess.run(
    ["git", "branch", "--show-current"], cwd=root, text=True, capture_output=True
).stdout.strip() or "не определена"
head = subprocess.run(
    ["git", "rev-parse", "HEAD"], cwd=root, text=True, capture_output=True
).stdout.strip() or "не определён"

source, css_removed = re.subn(
    r'(?m)^[ \t]*#full-subtitles\s*\{[^}]*\}\s*', '', source, count=1
)
source, html_removed = re.subn(
    r'<div\s+id=["\']full-subtitles["\']\s*>\s*</div>\s*', '', source, count=1
)
if not css_removed or not html_removed:
    raise SystemExit("Не удалось однозначно найти CSS и HTML нижней плашки. Резерв создан, файл не изменён.")

source = "\n".join(
    line for line in source.split("\n") if "full-subtitles" not in line
)

new_css = r"""
/* HEAD SUBTITLE SYNC FIX */
#subtitle-words {
    opacity: 0;
    transition: opacity .42s ease, transform .42s ease;
}
#subtitle-words.subtitle-visible {
    opacity: 1;
    transform: translateX(-50%) translateY(0);
}
#subtitle-words.subtitle-fading {
    opacity: 0;
    transform: translateX(-50%) translateY(-5px);
}
#subtitle-words .subtitle-word {
    opacity: 0;
    animation: subtitleWordIn .30s ease forwards;
}
#subtitle-words .subtitle-word.subtitle-word-out {
    animation: none;
    opacity: 0;
    transform: translateY(-4px);
    transition: opacity .28s ease, transform .28s ease;
}
#subtitle-pointer {
    transition: opacity .42s ease;
}
@keyframes subtitleWordIn {
    from { opacity: 0; transform: translateY(5px); }
    to { opacity: 1; transform: translateY(0); }
}
"""
style_pos = source.lower().rfind("</style>")
if style_pos < 0:
    raise SystemExit("Не найден закрывающий тег style. Резерв создан, файл не изменён.")
source = source[:style_pos] + new_css + "\n" + source[style_pos:]

new_function = r'''let subtitleFrameId = null;
let subtitleHideTimer = null;

function hideWordSubtitles() {
    const box = document.getElementById("subtitle-words");
    const pointer = document.getElementById("subtitle-pointer");
    if (subtitleFrameId !== null) {
        cancelAnimationFrame(subtitleFrameId);
        subtitleFrameId = null;
    }
    if (subtitleHideTimer !== null) {
        clearTimeout(subtitleHideTimer);
        subtitleHideTimer = null;
    }
    if (!box || box.style.display === "none") return;

    box.classList.remove("subtitle-visible");
    box.classList.add("subtitle-fading");
    if (pointer) pointer.style.opacity = "0";

    subtitleHideTimer = setTimeout(() => {
        box.replaceChildren();
        box.style.display = "none";
        box.classList.remove("subtitle-fading");
        if (pointer) {
            pointer.style.display = "none";
            pointer.style.opacity = "";
        }
        subtitleHideTimer = null;
    }, 440);
}

function showWordSubtitles(text, duration, startAt) {
    const box = document.getElementById("subtitle-words");
    const pointer = document.getElementById("subtitle-pointer");
    const words = (text || "").trim().split(/\s+/).filter(Boolean);

    if (subtitleFrameId !== null) {
        cancelAnimationFrame(subtitleFrameId);
        subtitleFrameId = null;
    }
    if (subtitleHideTimer !== null) {
        clearTimeout(subtitleHideTimer);
        subtitleHideTimer = null;
    }
    box.replaceChildren();
    box.classList.remove("subtitle-visible", "subtitle-fading");

    if (!words.length) {
        box.style.display = "none";
        if (pointer) pointer.style.display = "none";
        return;
    }

    // Слоги дают приблизительный ритм; небольшая задержка не позволяет тексту обгонять голос.
    const getWeight = (word) => {
        const clean = word.toLowerCase().replace(/[^а-яёa-z0-9]/gi, "");
        const syllables = (clean.match(/[аеёиоуыэюяaeiouy]/gi) || []).length;
        const punctuationPause = /[.!?…,:;]$/.test(word) ? 0.65 : 0;
        return Math.max(1, syllables) + punctuationPause;
    };

    const weights = words.map(getWeight);
    const totalWeight = weights.reduce((sum, weight) => sum + weight, 0);
    const lag = Math.min(0.22, Math.max(0.12, Math.max(0, duration) * 0.035));
    const usableDuration = Math.max(0, duration - lag);
    let elapsedWeight = 0;
    const items = words.map((word, index) => {
        const item = {
            word,
            at: lag + usableDuration * elapsedWeight / Math.max(1, totalWeight)
        };
        elapsedWeight += weights[index];
        return item;
    });

    box.style.display = "flex";
    box.style.opacity = "";
    if (pointer) {
        pointer.style.display = "block";
        pointer.style.opacity = "0";
    }
    updateSubtitlePointer();

    requestAnimationFrame(() => {
        box.classList.add("subtitle-visible");
        if (pointer) pointer.style.opacity = "1";
    });

    function updateSubtitlePointer() {
        const stage = document.getElementById("stage");
        const character = document.getElementById("char-bugor");
        const stageRect = stage.getBoundingClientRect();
        const characterRect = character.getBoundingClientRect();

        if (!stageRect.width || !stageRect.height || !characterRect.width || !characterRect.height) return;

        const subtitleTop = characterRect.top - stageRect.top - box.offsetHeight - 12;
        box.style.top = (Math.max(6, subtitleTop / stageRect.height * 100)) + "%";

        const mouthX = (characterRect.left + characterRect.width * 0.58 - stageRect.left) / stageRect.width * 100;
        const mouthY = (characterRect.top + characterRect.height * 0.43 - stageRect.top) / stageRect.height * 100 - 3;
        const wave = document.getElementById("subtitle-pointer-line");
        const wave2 = document.getElementById("subtitle-pointer-wave2");
        wave.setAttribute("d", "M " + (mouthX + 2.2) + " " + (mouthY - 1.8) + " Q " + (mouthX + 5.2) + " " + mouthY + " " + (mouthX + 2.2) + " " + (mouthY + 1.8));
        wave2.setAttribute("d", "M " + (mouthX + 4.5) + " " + (mouthY - 3.2) + " Q " + (mouthX + 9.5) + " " + mouthY + " " + (mouthX + 4.5) + " " + (mouthY + 3.2));
    }

    let nextIndex = 0;
    function tick() {
        const elapsed = Math.max(0, audioCtx.currentTime - startAt);

        while (nextIndex < items.length && items[nextIndex].at <= elapsed) {
            const item = items[nextIndex];
            const visibleWords = Array.from(
                box.querySelectorAll(".subtitle-word:not(.subtitle-word-out)")
            );

            if (visibleWords.length >= 4) {
                const oldest = visibleWords[0];
                oldest.classList.add("subtitle-word-out");
                setTimeout(() => oldest.remove(), 300);
            }

            const span = document.createElement("span");
            span.className = "subtitle-word";
            span.textContent = item.word;
            box.appendChild(span);
            nextIndex++;
        }

        if (nextIndex < items.length) {
            subtitleFrameId = requestAnimationFrame(tick);
        } else {
            subtitleFrameId = null;
        }
    }

    subtitleFrameId = requestAnimationFrame(tick);
}
'''
function_pattern = re.compile(
    r'let subtitleFrameId\s*=\s*null\s*;\s*function showWordSubtitles\(.*?(?=\nfunction createWindowEffects\(\))',
    re.S
)
source, function_count = function_pattern.subn(lambda _match: new_function, source, count=1)
if function_count != 1:
    raise SystemExit("Не удалось безопасно заменить функцию субтитров. Резерв создан, файл не изменён.")

cleanup_pattern = re.compile(
    r'\s*if \(subtitleFrameId !== null\) \{\s*cancelAnimationFrame\(subtitleFrameId\);\s*subtitleFrameId = null;\s*\}\s*'
    r'document\.getElementById\("subtitle-words"\)\.replaceChildren\(\);\s*'
    r'document\.getElementById\("subtitle-words"\)\.style\.display = "none";\s*'
    r'document\.getElementById\("subtitle-pointer"\)\.style\.display = "none";'
)
source, cleanup_count = cleanup_pattern.subn(lambda _match: "\n            hideWordSubtitles();", source, count=1)
if cleanup_count != 1:
    raise SystemExit("Не найден старый блок мгновенного скрытия субтитров в onended. Резерв создан, файл не изменён.")

if "full-subtitles" in source:
    raise SystemExit("Остались ссылки на нижнюю плашку. Файл не изменён.")
if "function hideWordSubtitles()" not in source or "subtitle-word-out" not in source:
    raise SystemExit("Проверка новой логики не пройдена. Файл не изменён.")

target.write_text(source, encoding="utf-8")
print("ГОТОВО: нижняя плашка удалена; субтитры остаются над головой и появляются с небольшой задержкой за голосом.")
print("Слова плавно появляются, последние четыре постепенно сменяются, вся плашка мягко исчезает после реплики.")
print(f"Резервная копия: {backup}")
print(f"Размер: {backup.stat().st_size} байт")
print(f"SHA-256: {digest}")
print(f"Ветка: {branch}")
print(f"HEAD до правки: {head}")

/**
 * The Contribute page's prose, read only by the build (entry-server.tsx renders
 * it into prerendered.ts); the browser keeps the prerendered markup instead.
 *
 * Written for scholars and students who do not write code. The English is the
 * original; the Chinese is written block for block against it, because
 * scripts/check-site.mjs compares the two pages' headings, paragraphs, list
 * items and links. No sentence here may claim that a person verified an entry:
 * submissions get a person-directed review (Claude checks, the maintainer
 * decides), and the page says exactly that.
 */
import type { ReactNode } from "react";
import type { Lang } from "../i18n";
import { ISSUES_URL, SITE } from "../site";

const ENTRY_DIR = "skills/journal-atlas/references/journals";
const EXAMPLE = { file: "psychology/theory-and-psychology.md", slug: "theory-and-psychology" };
const FILE_URL = `${SITE.repoUrl}/blob/main/${ENTRY_DIR}/${EXAMPLE.file}`;
const FOLDER_URL = `${SITE.repoUrl}/tree/main/${ENTRY_DIR}`;
const HISTORY_URL = `${SITE.repoUrl}/commits/main/${ENTRY_DIR}`;
const CONTRIBUTING_URL = `${SITE.repoUrl}/blob/main/CONTRIBUTING.md`;
const NEW_ISSUE_URL = `${ISSUES_URL}/new/choose`;
const SKILL_URL = `${SITE.repoUrl}/tree/main/skills/journal-atlas-contribute`;
export const ENDPOINT = `${SITE.apiUrl}/api/contribute`;

const ext = { target: "_blank", rel: "noreferrer" } as const;

const FileIcon = () => (
  <svg viewBox="0 0 24 24" width="28" height="28" aria-hidden="true" focusable="false" className="flow-icon">
    <path d="M6 2h8l4 4v16H6z" fill="none" strokeWidth="1.6" strokeLinejoin="round" />
    <path d="M14 2v4h4M9 11h6M9 14h6M9 17h4" fill="none" strokeWidth="1.6" strokeLinecap="round" />
  </svg>
);
const PageIcon = () => (
  <svg viewBox="0 0 24 24" width="28" height="28" aria-hidden="true" focusable="false" className="flow-icon">
    <rect x="3" y="4" width="18" height="16" rx="2" fill="none" strokeWidth="1.6" />
    <path d="M3 8h18M7 12h10M7 15h7" fill="none" strokeWidth="1.6" strokeLinecap="round" />
  </svg>
);
const ListIcon = () => (
  <svg viewBox="0 0 24 24" width="28" height="28" aria-hidden="true" focusable="false" className="flow-icon">
    <path d="M9 6h11M9 12h11M9 18h11" fill="none" strokeWidth="1.6" strokeLinecap="round" />
    <circle cx="4.5" cy="6" r="1.5" />
    <circle cx="4.5" cy="12" r="1.5" />
    <circle cx="4.5" cy="18" r="1.5" />
  </svg>
);
const Arrow = () => (
  <svg viewBox="0 0 32 16" width="32" height="16" aria-hidden="true" focusable="false" className="flow-arrow">
    <path d="M2 8h26M22 3l6 5-6 5" fill="none" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

/** Text file → entry page → recommendations, as three boxes and two arrows. */
function Flow({ steps, label }: { steps: [ReactNode, ReactNode, ReactNode]; label: string }) {
  const icons = [<FileIcon key="f" />, <PageIcon key="p" />, <ListIcon key="l" />];
  return (
    <figure className="flow" aria-label={label}>
      <div className="flow-row">
        {steps.map((s, i) => (
          <div className="flow-cell" key={i}>
            {i > 0 && <Arrow />}
            <div className="flow-step">
              {icons[i]}
              {s}
            </div>
          </div>
        ))}
      </div>
    </figure>
  );
}

interface Prose {
  intro: ReactNode;
  after: ReactNode;
}

export const CONTRIBUTE_PROSE: Record<Lang, Prose> = {
  en: {
    intro: (
      <>
        <h1>Help keep the journal entries right</h1>
        <p className="lede">
          Journal Atlas describes journals and conferences so that you can decide where to submit. What it most needs
          is what only people who submit and review know. You can add it here in a few minutes, without an account.
        </p>
        <section id="open-data">
          <h2>What open data means here</h2>
          <ul>
            <li>
              Every journal or conference is one plain text file. The page you read on this site is that file, shown
              as a web page: for example, the{" "}
              <a href={`/journals/${EXAMPLE.slug}/`}>Theory &amp; Psychology page</a> is{" "}
              <a href={FILE_URL} {...ext}>
                this file
              </a>
              . All of them sit in{" "}
              <a href={FOLDER_URL} {...ext}>
                one public folder
              </a>
              .
            </li>
            <li>
              Anyone can read, cite and reuse the entries, including in their own work, under{" "}
              <a href={SITE.license.contentUrl} {...ext}>
                {SITE.license.content}
              </a>{" "}
              (credit the source and share changes under the same terms). The code is under{" "}
              <a href={SITE.license.codeUrl} {...ext}>
                {SITE.license.code}
              </a>
              .
            </li>
            <li>
              Every change is public, with a date and a reason: you can see{" "}
              <a href={HISTORY_URL} {...ext}>
                the whole history
              </a>
              , so a correction can be checked and, if it was wrong, undone.
            </li>
            <li>
              Nobody owns the knowledge base in a way that could lock you out of it: if the project stopped tomorrow,
              the files and their history would stay usable.
            </li>
          </ul>
          <Flow
            label="How one text file becomes an entry page and then recommendations"
            steps={[
              <p key="a">
                <strong>One text file</strong>
                <span>per journal, in a public folder</span>
              </p>,
              <p key="b">
                <strong>An entry page</strong>
                <span>on this site, built from that file</span>
              </p>,
              <p key="c">
                <strong>Recommendations</strong>
                <span>here and in the AI skill, which read the same files</span>
              </p>,
            ]}
          />
          <p>
            So a correction you send does not fix one page: once it is written into the file, every page and every
            recommendation that reads the file uses it.
          </p>
        </section>
        <section id="ways">
          <h2>Three ways to take part</h2>
          <ol className="ways">
            <li>
              <strong>The form on this page.</strong> No account, a few minutes. Say what you know about a venue,
              what is wrong in an entry, or which venue is missing. <a href="#form">Go to the form</a>.
            </li>
            <li>
              <strong>An interview with your own AI assistant.</strong> If you use Claude Code or a similar tool, the{" "}
              <a href={SKILL_URL} {...ext}>
                contribute skill
              </a>{" "}
              asks you questions about a journal you know and writes the answers in the entries' format. It
              sends nothing: at the end it gives you a draft to paste into the form on this page.
            </li>
            <li>
              <strong>GitHub, if you use it.</strong> Open an{" "}
              <a href={NEW_ISSUE_URL} {...ext}>
                issue from a template
              </a>{" "}
              (report a mistake, share a submission experience, suggest a venue), or edit the file and open a pull
              request; the{" "}
              <a href={CONTRIBUTING_URL} {...ext}>
                contributing guide
              </a>{" "}
              explains how. Everything on GitHub is public from the start.
            </li>
          </ol>
          <p>
            Using an AI assistant to fill in or send the form is fine. Every submission is reviewed the same way,
            whoever or whatever typed it.
          </p>
        </section>
      </>
    ),
    after: (
      <>
        <section id="after">
          <h2>What happens after you send</h2>
          <ul>
            <li>
              Your submission goes into a review queue on the project's server. It is not published, and nothing goes
              live automatically.
            </li>
            <li>
              The review is directed by a person: Claude, an AI model, checks what you sent against the sources it
              can find, and the maintainer decides whether and how it goes into an entry. A submission without a
              source can still help, for example by pointing at something to look up.
            </li>
            <li>
              If it is accepted, the change appears as a public edit to the entry's file, with the date; that edit
              is the record. Your text may be quoted or reworded there. This can take a while; one person maintains
              the project.
            </li>
            <li>
              Your contact, if you gave one, is never published. Your address and browser details are not stored
              with what you send. Rejected submissions are deleted within 90 days; see{" "}
              <a href="/privacy/#contributions">Privacy</a>.
            </li>
          </ul>
        </section>
        <details className="agents" id="agents">
          <summary>For AI agents and scripts</summary>
          <p>
            Send a JSON object with <code>POST</code> to <code>{ENDPOINT}</code> (no key; the same limits as the
            form). An answer of <code>202</code> carries an <code>id</code>. Fields:
          </p>
          <ul>
            <li>
              <code>kind</code>: one of <code>experience</code>, <code>correction</code>, <code>new_venue</code>,{" "}
              <code>patch</code> (a file from the contribute skill), <code>other</code>
            </li>
            <li>
              <code>venue</code>: up to 200 characters; required except for <code>other</code>
            </li>
            <li>
              <code>message</code>: required; up to 4,000 characters (20,000 for <code>patch</code>)
            </li>
            <li>
              <code>evidence</code>: optional, up to 1,000 characters: where and when, a link, a date
            </li>
            <li>
              <code>contact</code>: optional, up to 200 characters; never published
            </li>
            <li>
              <code>consent</code>: must be <code>true</code>, and only after the person agreed that the text may be
              published under CC BY-SA 4.0 after review
            </li>
            <li>
              <code>research_use</code>: optional, <code>true</code> or <code>false</code>, for an{" "}
              <code>experience</code> only: the person also agreed to later research use, asked apart from{" "}
              <code>consent</code>
            </li>
            <li>
              <code>source</code>: <code>site</code> or <code>skill</code>
            </li>
          </ul>
          <p>
            Leave out any other field, and leave the form's “Leave this field empty” field empty. Errors come back
            as <code>422</code> or <code>413</code> with a reason, <code>429</code> when sending too often, and{" "}
            <code>503</code> when the queue is closed.
          </p>
        </details>
      </>
    ),
  },
  "zh-Hant": {
    intro: (
      <>
        <h1>一起讓期刊條目保持正確</h1>
        <p className="lede">
          Journal Atlas 描述期刊與研討會，幫助你決定投到哪裡。它最需要的，是只有實際投稿與審稿的人才知道的事。你可以在這裡花幾分鐘補上，不需要帳號。
        </p>
        <section id="open-data">
          <h2>這裡的「開放資料」是什麼意思</h2>
          <ul>
            <li>
              每一本期刊或研討會就是一個純文字檔。你在本站讀到的頁面，就是那個檔案以網頁形式呈現：例如{" "}
              <a href={`/zh-hant/journals/${EXAMPLE.slug}/`}>Theory &amp; Psychology 的頁面</a>就是
              <a href={FILE_URL} {...ext}>
                這個檔案
              </a>
              。所有檔案都放在
              <a href={FOLDER_URL} {...ext}>
                同一個公開資料夾
              </a>
              裡。
            </li>
            <li>
              任何人都可以閱讀、引用、再利用這些條目，包括用在自己的作品中，授權為
              <a href={SITE.license.contentUrl} {...ext}>
                {SITE.license.content}
              </a>
              （註明出處，修改後以相同條款分享）。程式碼採用
              <a href={SITE.license.codeUrl} {...ext}>
                {SITE.license.code}
              </a>
              授權。
            </li>
            <li>
              每一次變更都是公開的，附有日期與理由：你可以看到
              <a href={HISTORY_URL} {...ext}>
                完整的歷史
              </a>
              ，所以一項修正可以被檢查，錯了也可以復原。
            </li>
            <li>沒有人能以把你擋在外面的方式擁有這個知識庫：就算專案明天停止，這些檔案與它們的歷史仍然可以使用。</li>
          </ul>
          <Flow
            label="一個文字檔如何變成條目頁面，再變成推薦"
            steps={[
              <p key="a">
                <strong>一個文字檔</strong>
                <span>每本期刊一個，放在公開資料夾</span>
              </p>,
              <p key="b">
                <strong>一個條目頁面</strong>
                <span>在本站，由那個檔案產生</span>
              </p>,
              <p key="c">
                <strong>推薦結果</strong>
                <span>本站與 AI skill 都讀同一批檔案</span>
              </p>,
            ]}
          />
          <p>所以你送出的修正不只修好一個頁面：一旦寫進檔案，每個讀這個檔案的頁面與推薦都會用上它。</p>
        </section>
        <section id="ways">
          <h2>三種參與方式</h2>
          <ol className="ways">
            <li>
              <strong>本頁的表單。</strong>不需帳號，幾分鐘就好。說說你對某本期刊的了解、某個條目哪裡有誤，或缺了哪本期刊。
              <a href="#form">前往表單</a>。
            </li>
            <li>
              <strong>和你自己的 AI 助理訪談。</strong>如果你用 Claude Code 或類似工具，
              <a href={SKILL_URL} {...ext}>
                貢獻 skill
              </a>
              會就你熟悉的期刊問你問題，並把回答寫成條目的格式。它不會送出任何內容：結束時會給你一份草稿，由你貼到本頁的表單。
            </li>
            <li>
              <strong>GitHub，如果你有在用。</strong>用範本
              <a href={NEW_ISSUE_URL} {...ext}>
                開一則 issue
              </a>
              （回報錯誤、分享投稿經驗、建議收錄），或直接修改檔案並開 pull request；
              <a href={CONTRIBUTING_URL} {...ext}>
                貢獻指南
              </a>
              說明了怎麼做。GitHub 上的一切從一開始就是公開的。
            </li>
          </ol>
          <p>用 AI 助理幫你填寫或送出表單沒有問題。每一份送出的內容都以同樣方式審閱，不論是誰或什麼工具打的字。</p>
        </section>
      </>
    ),
    after: (
      <>
        <section id="after">
          <h2>送出之後會發生什麼</h2>
          <ul>
            <li>你送出的內容會進入專案伺服器上的審閱佇列。它不會被公開，也沒有任何東西會自動上線。</li>
            <li>
              審閱由人主導：AI 模型 Claude 會對照它能找到的來源檢查你送出的內容，再由維護者決定是否、以及如何寫進條目。沒有附來源的內容也可能有幫助，例如指出值得查證的地方。
            </li>
            <li>
              如果被採用，變更會以該條目檔案的公開修改呈現，附上日期；那次修改就是紀錄。你的文字可能會被引用或改寫。這可能需要一段時間；專案由一個人維護。
            </li>
            <li>
              你留下的聯絡方式永遠不會公開。你的位址與瀏覽器資訊不會和你送出的內容一起保存。未採用的內容會在 90 天內刪除；見
              <a href="/zh-hant/privacy/#contributions">隱私</a>。
            </li>
          </ul>
        </section>
        <details className="agents" id="agents">
          <summary>給 AI agent 與程式</summary>
          <p>
            以 <code>POST</code> 送一個 JSON 物件到 <code>{ENDPOINT}</code>（不需金鑰；限制與表單相同）。回應 <code>202</code>{" "}
            時會帶一個 <code>id</code>。欄位：
          </p>
          <ul>
            <li>
              <code>kind</code>：<code>experience</code>、<code>correction</code>、<code>new_venue</code>、
              <code>patch</code>（貢獻 skill 產生的檔案）、<code>other</code> 之一
            </li>
            <li>
              <code>venue</code>：最多 200 字元；除 <code>other</code> 外必填
            </li>
            <li>
              <code>message</code>：必填；最多 4,000 字元（<code>patch</code> 為 20,000）
            </li>
            <li>
              <code>evidence</code>：選填，最多 1,000 字元：出處與時間、連結、日期
            </li>
            <li>
              <code>contact</code>：選填，最多 200 字元；永遠不會公開
            </li>
            <li>
              <code>consent</code>：必須為 <code>true</code>，而且只能在當事人同意文字於審閱後依 CC BY-SA 4.0 公開之後
            </li>
            <li>
              <code>research_use</code>：選填，<code>true</code> 或 <code>false</code>，只用於 <code>experience</code>：
              當事人另外同意日後用於研究，要和 <code>consent</code> 分開詢問
            </li>
            <li>
              <code>source</code>：<code>site</code> 或 <code>skill</code>
            </li>
          </ul>
          <p>
            不要附其他欄位，表單中的「此欄請留空」欄位請留空。錯誤會以 <code>422</code> 或 <code>413</code> 附上原因回應，送出太頻繁時為{" "}
            <code>429</code>，佇列關閉時為 <code>503</code>。
          </p>
        </details>
      </>
    ),
  },
};

export interface RecentChange {
  hash: string;
  date: string;
  subject: string;
}

const RECENT_TEXT: Record<Lang, { title: string; intro: string; all: string }> = {
  en: {
    title: "Recent changes",
    intro: "The latest edits to the entries, newest first, as recorded in the public history:",
    all: "All changes",
  },
  "zh-Hant": {
    title: "最近的變更",
    intro: "條目最近的修改，新的在前，取自公開的歷史紀錄（說明為英文）：",
    all: "所有變更",
  },
};

/** The last commits to the entries, listed at build time; nothing when git gave none. */
export function RecentChanges({ lang, changes }: { lang: Lang; changes: RecentChange[] }) {
  const t = RECENT_TEXT[lang];
  return (
    <section id="recent-changes">
      <h2>{t.title}</h2>
      <p>{t.intro}</p>
      <ol className="recent-changes">
        {changes.map((c) => (
          <li key={c.hash}>
            <time dateTime={c.date}>{c.date}</time>{" "}
            <a href={`${SITE.repoUrl}/commit/${c.hash}`} lang="en" {...ext}>
              {c.subject}
            </a>
          </li>
        ))}
      </ol>
      <p>
        <a href={HISTORY_URL} {...ext}>
          {t.all}
        </a>
      </p>
    </section>
  );
}

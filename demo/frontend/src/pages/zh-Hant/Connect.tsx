import { CodeBlock } from "../../components/CodeBlock";
import { RailLayout, sections } from "../../components/PageRail";
import { MCP_COMMAND, MCP_URL, SITE } from "../../site";

const S = sections([
  ["address", "網址"],
  ["claude", "在 Claude"],
  ["terminal", "在 Claude Code"],
  ["chatgpt", "在 ChatGPT"],
  ["ask", "可以問什麼"],
  ["sent", "會送出什麼、留下什麼"],
  ["limits", "使用前要知道的事"],
] as const);

/**
 * 繁體中文版 of pages/Connect.tsx, section for section. The English is the
 * original; scripts/check-site.mjs fails the build if the two drift apart.
 */
export default function Connect() {
  return (
    <RailLayout toc={S.items}>
    <article className="prose">
      <h1>讓你自己的 AI 連到 Journal Atlas</h1>
      <p className="lede">
        把一個網址加進 Claude 之類的 AI 助理，它在幫你處理論文時，就能直接查這裡的期刊、研討會和開放中的徵稿。不用註冊，也不用安裝。
      </p>

      <section id="address">
        <h2>{S.h("address")}</h2>
        <CodeBlock text={MCP_URL} />
        <p>
          這個網址使用 Model Context Protocol（MCP），許多 AI 助理和編輯器都支援。不需要登入，而且只能讀取：你或你的 AI 在那裡做什麼，都不會改動任何資料。
        </p>
      </section>

      <section id="claude">
        <h2>{S.h("claude")}</h2>
        <ol>
          <li>
            在 claude.ai 或桌面版打開
            <a href="https://claude.ai/customize/connectors" target="_blank" rel="noreferrer">
              連接器頁面
            </a>
            。
          </li>
          <li>選 <strong>Add</strong>，再選 <strong>Add custom connector</strong>。</li>
          <li>貼上網址，選 <strong>Continue</strong>。如果問登入方式，選 <strong>No sign-in</strong>。</li>
          <li>選 <strong>Add</strong>。之後在對話裡按 <strong>+</strong>，到 <strong>Connectors</strong> 把它打開。</li>
        </ol>
        <p>
          每種方案都能用；免費方案只能加一個自訂連接器。Team 或 Enterprise 組織要由擁有者先加入。（
          <a href="https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp" target="_blank" rel="noreferrer">
            Claude 官方說明
          </a>
          ，2027-01-01 查閱）
        </p>
      </section>

      <section id="terminal">
        <h2>{S.h("terminal")}</h2>
        <p>在終端機執行一次，之後所有專案都能用：</p>
        <CodeBlock text={MCP_COMMAND} />
        <p>
          如果你已經在用{" "}
          <a href={`${SITE.repoUrl}#installation`} target="_blank" rel="noreferrer">
            Journal Atlas 的 skill
          </a>
          ，就不需要再加這個。skill 讀的是你自己電腦上的檔案，不會送任何東西過來。
        </p>
      </section>

      <section id="chatgpt">
        <h2>{S.h("chatgpt")}</h2>
        <p>
          官方說明寫的是網頁版 ChatGPT 的 Business、Enterprise 和 Edu 方案，可能要由管理員開放。說明裡沒有提到個人方案。（
          <a href="https://help.openai.com/en/articles/12584461-developer-mode-apps-and-full-mcp-connectors-in-chatgpt-beta" target="_blank" rel="noreferrer">
            ChatGPT 官方說明
          </a>
          ，2027-01-01 查閱）
        </p>
        <ol>
          <li>
            打開
            <a href="https://chatgpt.com/plugins" target="_blank" rel="noreferrer">
              外掛頁面
            </a>
            ，按加號，再選 <strong>Add custom MCP server</strong>。
          </li>
          <li>取個名稱，把網址貼進 <strong>Server URL</strong>，驗證方式選 <strong>No authentication</strong>。</li>
          <li>看過警告並勾選確認，再選 <strong>Create as a plugin</strong>。</li>
          <li>安裝這個外掛，開一個新對話，輸入 <strong>@</strong> 選它。</li>
        </ol>
      </section>

      <section id="ask">
        <h2>{S.h("ask")}</h2>
        <p>把論文交給你的 AI，或描述給它聽，然後用自己的話、自己的語言問。例如：</p>
        <ul>
          <li>「這是我的摘要。我付不出刊登費，哪些期刊適合？」</li>
          <li>「為什麼這本期刊不在名單上？」</li>
          <li>「關於照顧倫理的特刊，哪些在兩個月內截止？」</li>
          <li>「哪些哲學期刊收超過 12,000 字的稿子？」</li>
          <li>「這本期刊對 AI 寫的文字怎麼規定？」</li>
        </ul>
      </section>

      <section id="sent">
        <h2>{S.h("sent")}</h2>
        <p>
          讀論文的是你的 AI。它送到這裡的，是它從論文讀出來的條件，例如主題、方法、長度和預算，或是你要搜尋的字詞。這些工具不要求論文的文字，但 AI 會在搜尋裡寫什麼，由它自己決定。送來的內容都不儲存，只保留每天每個工具用了幾次。見<a href="/zh-hant/privacy/#assistants">隱私</a>。
        </p>
      </section>

      <section id="limits">
        <h2>{S.h("limits")}</h2>
        <ul>
          <li>
            符合分數比的是條目記載的內容和你的 AI 說的論文條件。它不是錄取機率，也沒有拿真實的投稿結果驗證過。
          </li>
          <li>
            條目由 AI 依公開網頁寫成，沒有人逐筆查核過。每次回答都會附上條目是怎麼寫成的、最後查證日期，以及哪些欄位空白。你的 AI 可能會略過這些，所以請主動問，投稿前也請看官方頁。
          </li>
          <li>所有人共用每分鐘的次數上限。到了上限，回答會說要等多久。</li>
        </ul>
        <p>
          每個工具要什麼、給什麼，寫在
          <a href={`${SITE.repoUrl}/blob/main/docs/MCP.md`} target="_blank" rel="noreferrer">
            文件
          </a>
          裡（頁首可切換中文）。有問題請<a href="/zh-hant/contribute/">告訴我們</a>。
        </p>
      </section>
    </article>
    </RailLayout>
  );
}

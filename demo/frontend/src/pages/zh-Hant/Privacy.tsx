import { RailLayout, sections } from "../../components/PageRail";
import { providerLabel, useHealth } from "../../api";
import { prerendered } from "../../prerendered";
import { ISSUES_URL, SITE } from "../../site";

const S = sections([
  ["your-text", "你貼上的文字"],
  ["api-keeps", "API 保存什麼"],
  ["assistants", "如果你連接自己的 AI"],
  ["contributions", "你為貢獻而送出的內容"],
  ["editorial-boards", "列在編輯委員會名單上的人"],
  ["browser", "在你的瀏覽器中"],
  ["others", "還有誰會經手"],
  ["questions", "問題與請求"],
] as const);

/** Bump with any change to what the site or API collects or who receives it. Same date as the English page. */
const EFFECTIVE = "2027-01-01";

/**
 * 繁體中文版 of pages/Privacy.tsx, written section for section against it. The
 * English is the original; this says the same things about what is kept and who
 * receives what, and no more reassuringly. scripts/check-site.mjs fails the
 * build if the two differ in sections, table rows, list items or links.
 */
export default function Privacy() {
  const health = useHealth().data;
  const provider = providerLabel(health?.provider);
  const limits = health?.limits;

  return (
    <RailLayout toc={S.items}>
    <article className="prose">
      <h1>隱私：你貼上的文字會怎麼處理</h1>
      <p className="lede">
        Journal Atlas 沒有帳號。它主要處理的是你輸入或貼上的論文描述，而這份描述會離開本站：它會被送到語言模型供應商供其閱讀。
      </p>
      <p className="footnote">生效日 {EFFECTIVE}。儲存庫的歷史紀錄就是本頁的變更紀錄。</p>

      <section id="your-text">
        <h2>{S.h("your-text")}</h2>
        <ul>
          <li>
            它從你的瀏覽器送到示範的 API，再由 API 送到語言模型供應商
            {provider ? `（目前為 ${provider}，依 API 回報）` : ""}
            。供應商閱讀它以擷取你論文的屬性；而為了撰寫推薦與任何追問，會再連同知識庫的摘錄收到一次。你輸入來找徵稿的句子也走同樣的路徑，只送一次，用來讀出你要的主題、類型和日期。
          </li>
          <li>API 沒有資料庫，也不會把你貼上的文字寫到任何地方。它只在請求進行的期間存在於記憶體中。</li>
          <li>
            供應商保留什麼、保留多久，由供應商自己的條款決定，不由本專案決定。在貼上任何你不會直接送給該供應商的內容之前，請先閱讀這些條款。
          </li>
          <li>
            請貼摘要或概述，不要貼審查中或受協議約束的稿件，也不要貼關於研究參與者的資料。示範基於成本會限制長度，而這個上限也是一種提醒。
          </li>
        </ul>
        <p>
          如果你希望沒有任何東西離開你自己的機器，skill 跑在你自己的 AI 工作階段裡、用你自己的金鑰，直接讀你的檔案；見
          <a href="/zh-hant/">首頁</a>的安裝說明。
        </p>
      </section>

      <section id="api-keeps">
        <h2>{S.h("api-keeps")}</h2>
        <ul>
          <li>
            為了執行上限，它會依訪客位址計算請求次數
            {limits
              ? `（每人每小時 ${limits.per_client_hourly_limit} 次、每天 ${limits.per_client_daily_limit} 次，所有人合計每天 ${limits.global_daily_limit} 次）`
              : ""}
            。位址只存在行程的記憶體中，行程重新啟動就消失。只有每天的總次數上限，會把每次請求發生的時間（到分鐘，不含位址）存在伺服器上的檔案裡一天。狀態頁只顯示總數，絕不顯示位址。
          </li>
          <li>
            它也保存匿名的每日彙總，讓維護者知道示範有沒有人用：跑了幾次搜尋、各次是從稿子、從方向開始，還是找徵稿、各次如何結束（完成、停下來問問題、沒找到、失敗、被拒絕、被放棄）、最佳符合期刊所在的領域，以及追問了幾次。這些彙總不含位址、不含你文字的任何部分、也不含識別碼；它們存成伺服器上的一個小檔案，重新啟動也不會歸零，保留 30 天，並公開在
            <a href="/zh-hant/status/">狀態頁</a>。
          </li>
          <li>
            為了讓花費不超過每月上限，它會累計模型呼叫的費用。那個檔案記的是當月和當天的金額、每月上限、每次搜尋的平均花費，以及當月顯示過的最低剩餘次數，沒有誰搜尋了什麼。
          </li>
          <li>
            如果呼叫模型供應商失敗，錯誤會寫進伺服器日誌，讓維護者能修復。那是供應商的錯誤訊息，不是你的文字，但供應商可能回傳的每一種錯誤格式並未逐一稽核。
          </li>
          <li>
            站前面的網頁伺服器與 API 以網頁伺服器通常的方式處理請求，可能在自己的日誌中記錄位址、網址、時間與瀏覽器的 user-agent 字串。此外，本站頁面會載入 Cloudflare Web Analytics（見下方）；除此之外與上述匿名彙總，本專案不做其他計數。
          </li>
        </ul>
      </section>

      <section id="assistants">
        <h2>{S.h("assistants")}</h2>
        <p>
          如果你<a href="/zh-hant/connect/">把 AI 助理連到</a> Journal Atlas，助理會把它從論文讀出來的條件送到 API，例如主題、方法、長度和預算，或是你的搜尋字詞。API 不要求論文的文字，也不會把任何東西轉交給模型供應商。送來的內容不儲存，只在上面那份公開的彙總裡，記下每天每個工具用了幾次。助理本身會保留什麼，由製作它的公司決定。
        </p>
      </section>

      {/* Build-time markup (locales/privacyContrib.tsx via prerendered.ts): plain prose, kept out of the bundle. */}
      <div className="privacy-contrib" dangerouslySetInnerHTML={{ __html: prerendered("privacy-contrib:zh-Hant", ".privacy-contrib") }} />

      <section id="browser">
        <h2>{S.h("browser")}</h2>
        <p>
          本站不設 cookie，也不使用 local 或 session storage。本站載入一個第三方腳本：由 Cloudflare 加進頁面的 Cloudflare Web Analytics。它同樣不設 cookie、不使用 local storage，送給 Cloudflare 的是彙總數字：瀏覽了哪一頁、來源網址、國家、瀏覽器與裝置類型，以及頁面載入時間。詳見{" "}<a href="https://www.cloudflare.com/web-analytics/" target="_blank" rel="noreferrer">Cloudflare Web Analytics</a>{" "}與{" "}<a href="https://www.cloudflare.com/privacypolicy/" target="_blank" rel="noreferrer">Cloudflare 隱私權政策</a>。本站沒有廣告，也沒有其他第三方的分析、字型或圖片；若出現其他第三方資源，建置就會失敗。通往 GitHub 與其他地方的連結在你點擊之前不會做任何事，點擊之後則適用該網站自己的政策。
        </p>
      </section>

      <section id="others">
        <h2>{S.h("others")}</h2>
        <table className="plain-table">
          <caption className="sr-only">第三方及其處理的內容</caption>
          <thead>
            <tr>
              <th scope="col">對象</th>
              <th scope="col">處理的內容</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <th scope="row">Cloudflare</th>
              <td>提供本站的頁面，並看到對這些頁面的一般網頁請求。你貼上的文字直接送到 API 主機；API 的位址目前沒有經過 Cloudflare。另在頁面上執行 Cloudflare Web Analytics（頁面瀏覽、來源網址、國家、瀏覽器與裝置類型的彙總數字；不設 cookie）。</td>
            </tr>
            <tr>
              <th scope="row">API 主機</th>
              <td>由維護者營運的一台租用虛擬伺服器。它接收你貼上的文字，並轉交給下面的供應商；也保存你選擇送出的貢獻，直到審閱完畢。</td>
            </tr>
            {SITE.contact.email && (
              <tr>
                <th scope="row">專案信箱</th>
                <td>僅在你寫信給它時。這個位址會轉寄到維護者自己的信箱，所以你的位址與訊息會在那裡保存，直到維護者不再保留為止。本站本身不收集電子郵件位址。</td>
              </tr>
            )}
            <tr>
              <th scope="row">{provider ?? "模型供應商"}</th>
              <td>接收你貼上的文字，以及隨附的知識庫摘錄，以產生每一次回答。</td>
            </tr>
          </tbody>
        </table>
        <p className="footnote">這個表格會與供應商或主機的任何更動在同一次變更中一起修改。上面的供應商名稱是從 API 讀取的。</p>
      </section>

      <section id="questions">
        <h2>{S.h("questions")}</h2>
        <p>
          除非你透過貢獻表單或 skill 送出過內容，專案沒有儲存任何能識別你的東西，我們這邊沒有資料可以查或刪。要撤回一份貢獻，請附上你拿到的編號。其他事情請在 GitHub{" "}
          <a href={ISSUES_URL} target="_blank" rel="noreferrer">
            開一則 issue
          </a>
          ；請勿在其中放入私人資訊，因為 issue 是公開的。
          {SITE.contact.email && (
            <>
              若是私人的事，或你不用 GitHub，請寫信到 <a href={`mailto:${SITE.contact.email}`}>{SITE.contact.email}</a>。
            </>
          )}
        </p>
      </section>
    </article>
    </RailLayout>
  );
}

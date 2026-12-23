/**
 * The privacy page's section on contributions, read only by the build
 * (entry-server.tsx renders it into prerendered.ts) so its text costs the
 * bundle nothing. Plain prose with no live values. The English is the
 * original; the Chinese says the same and no more reassuringly.
 */
import type { ReactNode } from "react";
import type { Lang } from "../i18n";

export const PRIVACY_CONTRIB: Record<Lang, ReactNode> = {
  en: (
    <>
    <section id="contributions">
      <h2>What you send to contribute</h2>
      <p>
        The <a href="/contribute/">contribute form</a> is the one place where the project keeps what
        you write. This applies only if you choose to send something. The contribute skill
        writes a draft and sends nothing; a copy installed before 23 December 2026
        can still send, after asking you.
      </p>
      <ul>
        <li>
          What is kept: the fields you filled in (what kind of contribution, the
          venue, your message, where and when, and a contact if you gave one),
          your agreement to publication and to research use, whether it came from the site or the
          skill, a random reference number and the time it arrived. Your address
          and your browser&apos;s details are not stored with it.
        </li>
        <li>
          Where: in files on the project&apos;s API host, until it is reviewed.
          Claude checks it against sources and the maintainer decides; nothing is
          published automatically.
        </li>
        <li>
          For how long: a submission that is not used is deleted within 90 days
          of that decision. One that is used is kept until it is written into the
          public repository, then deleted; the public edit is the record.
        </li>
        <li>
          Research use is a separate, optional agreement, asked for an
          experience only. If you gave it and your report is used, the project
          keeps your reference number, the venue and the dates after the rest is
          deleted, so that it knows which reports it may study. No study is
          planned or under ethics review yet. Quote your reference number to
          withdraw this agreement.
        </li>
        <li>
          Your contact is never published. Your text may be published in the
          knowledge base under CC BY-SA 4.0, as you agreed when sending.
        </li>
        <li>
          To limit abuse, the API counts submissions per address (a few an hour)
          in memory only, as it does for searches.
        </li>
      </ul>
    </section>
    <section id="editorial-boards">
      <h2>People listed on editorial boards</h2>
      <p>
        The repository also holds a list of who sits on which journal&apos;s
        editorial board, so that authors can see the editorial networks behind
        the venues they are choosing between. It covers a first set of
        journals and grows in batches. The site shows it on each of those
        journals&apos; pages and, for people on more than one board, on{" "}
        <a href="/boards/">Editorial boards across journals</a>; search engines
        may index both.
      </p>
      <ul>
        <li>
          What is recorded: a person&apos;s name, role and institution, and an
          ORCID if the journal&apos;s page links one, with the address of that
          page and the date it was read. All of it is copied from the
          journals&apos; own public editorial-board pages.
        </li>
        <li>No e-mail address, nationality, photograph or description of anyone is recorded.</li>
        <li>
          If you are listed and something is wrong, or you want your entry
          removed, say so through the <a href="/contribute/">contribute form</a>{" "}
          or a GitHub issue. A removal is made without asking why, and the aim is
          to make it within 7 days; how it works is described in the{" "}
          <a href="https://github.com/Zaious/journal-atlas/blob/main/data/editorial-boards/README.md">board data&apos;s README</a>.
        </li>
      </ul>
    </section>
    </>
  ),
  "zh-Hant": (
    <>
    <section id="contributions">
      <h2>你為貢獻而送出的內容</h2>
      <p>
        <a href="/zh-hant/contribute/">貢獻表單</a>是本專案唯一會保存你所寫內容的地方。這只在你自己選擇送出時才適用。貢獻 skill 只寫草稿，不會送出；2026 年 12 月 23 日前安裝的版本仍可能在問過你之後送出。
      </p>
      <ul>
        <li>
          保存的內容：你填寫的欄位（貢獻類型、期刊或研討會、你的訊息、出處與時間，以及你若有留下的聯絡方式）、你對公開與研究使用的同意、內容來自本站還是 skill、一個隨機編號與送達時間。你的位址與瀏覽器資訊不會和它一起保存。
        </li>
        <li>保存在哪裡：專案 API 主機上的檔案，直到審閱完畢。Claude 會對照來源檢查，由維護者決定；不會自動公開任何東西。</li>
        <li>保存多久：未採用的內容會在決定後 90 天內刪除。採用的內容保存到寫進公開儲存庫為止，之後刪除；那次公開修改就是紀錄。</li>
        <li>用於研究是另外的選填同意，只在分享經驗時詢問。如果你同意，而且回報被採用，其他內容刪除後，專案會留下你的編號、期刊名稱與日期，才知道哪些回報可以用於研究。目前沒有這樣的研究，也還沒有送倫理審查。附上編號就可以撤回這項同意。</li>
        <li>你的聯絡方式永遠不會公開。你的文字可能依 CC BY-SA 4.0 公開在知識庫中，這是你送出時同意的。</li>
        <li>為了限制濫用，API 會依位址計算送出次數（每小時幾次），只存在記憶體中，和搜尋相同。</li>
      </ul>
    </section>
    <section id="editorial-boards">
      <h2>列在編輯委員會名單上的人</h2>
      <p>儲存庫也保存一份「誰在哪本期刊的編輯委員會」名單，讓作者在挑選投稿對象時看得到期刊背後的編輯網絡。目前先涵蓋第一批期刊，之後分批擴大。本站在這些期刊各自的頁面上列出名單，同時在多個編委會的人另列於<a href="/zh-hant/boards/">跨刊編委</a>；兩者都可能被搜尋引擎收錄。</p>
      <ul>
        <li>記錄的內容：姓名、職稱、所屬機構，以及期刊頁面有連結時的 ORCID，並附上該頁網址與讀取日期。全部抄自期刊自己公開的編委頁面。</li>
        <li>不記錄任何人的 email、國籍、照片或描述。</li>
        <li>
          如果你在名單上，發現資料有誤，或希望移除自己的資料，請透過<a href="/zh-hant/contribute/">貢獻表單</a>或 GitHub issue 告訴我們。移除不需要說明理由，目標是在 7 天內完成；做法寫在<a href="https://github.com/Zaious/journal-atlas/blob/main/data/editorial-boards/README.md">編委資料的說明文件</a>。
        </li>
      </ul>
    </section>
    </>
  ),
};

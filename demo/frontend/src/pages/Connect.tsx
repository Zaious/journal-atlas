import { CodeBlock } from "../components/CodeBlock";
import { RailLayout, sections } from "../components/PageRail";
import { MCP_COMMAND, MCP_URL, SITE } from "../site";

const S = sections([
  ["address", "The address"],
  ["claude", "In Claude"],
  ["terminal", "In Claude Code"],
  ["chatgpt", "In ChatGPT"],
  ["ask", "What to ask"],
  ["sent", "What is sent, and what is kept"],
  ["limits", "What to keep in mind"],
] as const);

/**
 * How to connect an assistant to the MCP address (demo/backend/mcp_server.py).
 *
 * The steps were read on the makers' own help pages on 2027-01-01, which are
 * linked beside them; those menus change, so the link matters more than the
 * steps. The address itself redirects a browser here.
 */
export default function Connect() {
  return (
    <RailLayout toc={S.items}>
    <article className="prose">
      <h1>Connect your own AI to Journal Atlas</h1>
      <p className="lede">
        Add one address to an assistant such as Claude, and it can look up journals, conferences and open calls for
        papers here while it helps you with your paper. There is no account and nothing to install.
      </p>

      <section id="address">
        <h2>{S.h("address")}</h2>
        <CodeBlock text={MCP_URL} />
        <p>
          It speaks the Model Context Protocol (MCP), which many assistants and editors support. It needs no sign-in, and
          it can only read: nothing you or your assistant do there changes anything.
        </p>
      </section>

      <section id="claude">
        <h2>{S.h("claude")}</h2>
        <ol>
          <li>
            Open{" "}
            <a href="https://claude.ai/customize/connectors" target="_blank" rel="noreferrer">
              the connectors page
            </a>{" "}
            on claude.ai or in the desktop app.
          </li>
          <li>Choose <strong>Add</strong>, then <strong>Add custom connector</strong>.</li>
          <li>Paste the address and choose <strong>Continue</strong>. If it asks for a sign-in method, choose <strong>No sign-in</strong>.</li>
          <li>Choose <strong>Add</strong>. In a chat, switch it on under <strong>+</strong>, <strong>Connectors</strong>.</li>
        </ol>
        <p>
          This works on every plan; the free one allows one custom connector. In a Team or Enterprise organization, an
          owner adds it first. (
          <a href="https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp" target="_blank" rel="noreferrer">
            Claude&apos;s own guide
          </a>
          , read 2027-01-01)
        </p>
      </section>

      <section id="terminal">
        <h2>{S.h("terminal")}</h2>
        <p>Run this once in a terminal. It then works in all your projects:</p>
        <CodeBlock text={MCP_COMMAND} />
        <p>
          If you already use the{" "}
          <a href={`${SITE.repoUrl}#installation`} target="_blank" rel="noreferrer">
            Journal Atlas skill
          </a>
          , you do not need this as well. The skill works from files on your own computer, and sends nothing here.
        </p>
      </section>

      <section id="chatgpt">
        <h2>{S.h("chatgpt")}</h2>
        <p>
          ChatGPT&apos;s guide describes this for ChatGPT Business, Enterprise and Edu on the web, where an administrator may
          have to allow it. It does not mention the personal plans. (
          <a href="https://help.openai.com/en/articles/12584461-developer-mode-apps-and-full-mcp-connectors-in-chatgpt-beta" target="_blank" rel="noreferrer">
            ChatGPT&apos;s own guide
          </a>
          , read 2027-01-01)
        </p>
        <ol>
          <li>
            Open{" "}
            <a href="https://chatgpt.com/plugins" target="_blank" rel="noreferrer">
              the plugins page
            </a>
            , choose the plus button, then <strong>Add custom MCP server</strong>.
          </li>
          <li>Give it a name, paste the address as the <strong>Server URL</strong>, and choose <strong>No authentication</strong>.</li>
          <li>Read the warning, confirm it, and choose <strong>Create as a plugin</strong>.</li>
          <li>Install the plugin, start a new chat, type <strong>@</strong> and pick it.</li>
        </ol>
      </section>

      <section id="ask">
        <h2>{S.h("ask")}</h2>
        <p>Give your assistant the paper, or describe it, and ask in your own words and language. For example:</p>
        <ul>
          <li>&ldquo;Here is my abstract. Which journals fit, if I cannot pay a fee?&rdquo;</li>
          <li>&ldquo;Why is this journal not on the list?&rdquo;</li>
          <li>&ldquo;Which special issues on care ethics close in the next two months?&rdquo;</li>
          <li>&ldquo;Which philosophy journals take papers of more than 12,000 words?&rdquo;</li>
          <li>&ldquo;What does this journal say about text written with AI?&rdquo;</li>
        </ul>
      </section>

      <section id="sent">
        <h2>{S.h("sent")}</h2>
        <p>
          Your assistant reads the paper. What it sends here is what it took from it, such as topics, method, length and
          budget, or the words you search for. The tools ask for no text from the paper, though an assistant decides itself
          what it writes into a search. Nothing that is sent is stored; only the number of times each tool was used per day
          is kept. See <a href="/privacy/#assistants">Privacy</a>.
        </p>
      </section>

      <section id="limits">
        <h2>{S.h("limits")}</h2>
        <ul>
          <li>
            A fit score compares what an entry records with what your assistant said about the paper. It is not a chance of
            acceptance, and it has not been tested against what happened to real submissions.
          </li>
          <li>
            The entries were written by AI from public pages, and nobody has checked them one by one. Every answer says how
            an entry was written, when it was last verified and what it leaves blank. Your assistant may leave that out, so
            ask for it, and read the official page before you submit.
          </li>
          <li>Everyone shares one limit per minute. If it is reached, the answer says how long to wait.</li>
        </ul>
        <p>
          What each tool takes and returns is in{" "}
          <a href={`${SITE.repoUrl}/blob/main/docs/MCP.md`} target="_blank" rel="noreferrer">
            the documentation
          </a>
          . If something does not work, <a href="/contribute/">tell us</a>.
        </p>
      </section>
    </article>
    </RailLayout>
  );
}

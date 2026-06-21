import re
import requests
import functools
from typing import List, Tuple, Dict

from loguru import logger
from bs4 import BeautifulSoup as bs

import ollama
import gradio as gr

try:
    import trafilatura
except ModuleNotFoundError as exc:
    raise ModuleNotFoundError(
        "trafilatura is required for URL extraction. Install it with `pip install trafilatura`."
    ) from exc

REQUEST_TIMEOUT = 10
USER_AGENT = "Mozilla/5.0 (compatible; biomedical-article-summariser/1.0; +https://example.com)"
session = requests.Session()
session.headers.update({"User-Agent": USER_AGENT})

SYS_PROMPT = """
You are an expert in biomedical text mining and information extraction.
You excel at breaking down complex articles into digestible contents for your audience.
Your audience can include students, early researchers, and professionals.
Summarize the key findings in the following article.
The summary should include:
- Main objectives of the study
- Key findings and results
- Methodologies used
- Implications of the findings
- Any limitations or future directions mentioned

Format: Provide the summary in bullet points and a short concluding paragraph.
The tone should be professional and clear.
"""


def catch_request_error(func):
    """Convert requests exceptions into runtime errors."""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except requests.RequestException as error:
            raise RuntimeError(f"Request error in {func.__name__}: {error}") from error
    return wrapper


def resolve_input(user_input: str) -> Dict[str, str]:
    if not user_input or not user_input.strip():
        raise ValueError("Please enter a PMCID or a full article URL.")

    value = user_input.strip()
    # Direct PMCID like "PMC1234567"
    if re.match(r"^PMC\d{5,8}$", value):
        return {"type": "pmc", "value": value}

    # If a URL contains a PMCID (e.g. https://.../PMC1234567), prefer treating it as a PMC
    pmc_in_url = re.search(r"(PMC\d{5,8})", value, flags=re.IGNORECASE)
    if pmc_in_url:
        return {"type": "pmc", "value": pmc_in_url.group(1).upper()}

    if value.lower().startswith(("http://", "https://")):
        return {"type": "url", "value": value}
    raise ValueError(
        "Invalid input. Provide either a PMCID like PMC1234567 or a public article URL starting with http/https."
    )


@catch_request_error
@logger.catch
def get_xml_from_url(url: str) -> bs:
    response = session.get(url, timeout=REQUEST_TIMEOUT)
    response.raise_for_status()
    return bs(response.content, "lxml-xml")


@catch_request_error
@logger.catch
def extract_from_pmc(pmc_id: str) -> Tuple[str, str]:
    url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmc_id}/fullTextXML"
    soup = get_xml_from_url(url)

    title_tag = soup.find("article-title")
    title = title_tag.get_text(" ", strip=True) if title_tag else "Untitled Article"

    body_tag = soup.find("body")
    if body_tag:
        paragraphs = [clean_text(p.get_text(" ", strip=True)) for p in body_tag.find_all("p")]
        body_text = " ".join([p for p in paragraphs if p])
        if body_text:
            return title, body_text

    abstract_tag = soup.find("abstract")
    if abstract_tag:
        paragraphs = [clean_text(p.get_text(" ", strip=True)) for p in abstract_tag.find_all("p")]
        abstract_text = " ".join([p for p in paragraphs if p])
        if abstract_text:
            return title, abstract_text

    raise RuntimeError(f"Could not extract text from PMC article {pmc_id}.")


@catch_request_error
@logger.catch
def extract_from_url(url: str) -> Tuple[str, str]:
    response = session.get(url, timeout=REQUEST_TIMEOUT)
    response.raise_for_status()
    html = response.text

    extracted = trafilatura.extract(
        html,
        url=url,
        fast=True,
        include_comments=False,
        include_formatting=False,
        include_links=False,
        no_fallback=False,
    )
    if not extracted:
        raise RuntimeError(f"Could not extract text from URL: {url}")

    title = None
    try:
        metadata = trafilatura.extract_metadata(html, default_url=url)
        title = metadata.get("title") if metadata else None
    except Exception:
        title = None

    if not title:
        page = bs(html, "html.parser")
        title_tag = page.find("title")
        title = title_tag.get_text(strip=True) if title_tag else "Untitled Article"

    return title, clean_text(extracted)


def clean_text(text: str) -> str:
    text = re.sub(r"\{.*?\}", "", text)
    text = re.sub(r"\[a-zA-Z]+", "", text)
    text = re.sub(r"\[\s*(\d+\s*(,\s*\d+\s*)*)\]", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def build_message(article_title: str, article_text: str, sys_prompt: str = SYS_PROMPT) -> List[Dict[str, str]]:
    user_prompt = f"""You are looking at an article with title: {article_title}.
The article text is as follows:
{article_text}

Summarize the article. Start your summary with one short sentence about the article
and then provide a bulleted list of the most important findings.
"""
    return [
        {"role": "system", "content": sys_prompt},
        {"role": "user", "content": user_prompt},
    ]


def generate_response(messages: List[Dict[str, str]], model: str) -> str:
    response = ollama.chat(model=model, messages=messages)
    return response["message"]["content"]


def summarize_long_text(text: str, model: str) -> str:
    estimated_tokens = len(text) // 4
    if estimated_tokens < 6000:
        return generate_response(build_message("Article", text), model)

    chunk_size = 9000 if estimated_tokens < 12000 else 12000
    overlap = 600 if estimated_tokens < 12000 else 800
    chunks = [text[i : i + chunk_size] for i in range(0, len(text), chunk_size - overlap)]

    chunk_summaries = []
    for index, chunk in enumerate(chunks, start=1):
        chunk_summaries.append(generate_response(build_message(f"Article (Part {index})", chunk), model))

    combined = "\\n\\n".join(chunk_summaries)
    final_messages = [
        {"role": "system", "content": SYS_PROMPT},
        {
            "role": "user",
            "content": f"""Synthesize a concise final summary from these chunk summaries:

{combined}""",
        },
    ]
    return generate_response(final_messages, model)


def summarize_article(article_input: str, model: str) -> str:
    resolved = resolve_input(article_input)
    if resolved["type"] == "pmc":
        title, text = extract_from_pmc(resolved["value"])
    else:
        title, text = extract_from_url(resolved["value"])

    if not text:
        raise gr.Error("Could not extract article text for summarization.")

    ollama.pull(model)
    summary = summarize_long_text(text, model)
    detected = "PMCID (Europe PMC)" if resolved["type"] == "pmc" else "Direct URL"
    return f"## 📝 Article Title: {title}\n\n**Detected input:** {detected}\n\n### 📌 Summary:\n{summary}"

INTRO_TXT = (
    "This is a Biomedical Article Summariser that accepts either a PMC ID (e.g., PMC1234567) "
    "or a direct article URL. If the URL contains a PMCID (for example an Europe PMC link), the app will automatically use the PMC API for the best extraction."
)
INST_TXT = (
    "Enter a PMCID or full URL and choose a model. "
    "If your URL contains a PMCID the app will prefer the Europe PMC XML endpoint for higher-fidelity extraction."
)


def gradio_ui() -> gr.Blocks:
    with gr.Blocks(theme=gr.themes.Soft()) as demo:
        gr.Markdown(
            """
            # 📄 Research Article Summariser
            Enter a PMC ID or a public article URL and get a polished, concise summary of the paper.
            """
        )

        with gr.Row():
            with gr.Column(scale=1, variant="panel"):
                gr.Markdown(
                    """
                    ### 📥 Input
                    """
                )
                gr.Markdown(
                    """
                    - Enter a PMCID like `PMC11314736` or a full article URL.
                    - If the URL contains a PMCID, the app will automatically use the Europe PMC extractor.
                    - Choose your model and click **Fetch and Summarize**.
                    """
                )

                article_input = gr.Textbox(
                    label="PMCID or Article URL",
                    placeholder="e.g., PMC1234567 or https://...",
                    lines=1,
                )

                gr.Examples(
                    examples=[
                        ["PMC11314736"],
                        ["https://europepmc.org/article/MED/PMC11314736"],
                        ["https://example.com/some-public-article"]
                    ],
                    inputs=article_input,
                )

                model_choice = gr.Dropdown(
                    choices=["llama3.2", "deepseek-r1", "gemma3", "mistral", "gpt-oss"],
                    value="llama3.2",
                    label="Select a model",
                )

                run_btn = gr.Button("Fetch and Summarize", variant="primary", size="lg")

            with gr.Column(scale=1, variant="panel"):
                gr.Markdown(
                    """
                    ### 📤 Output
                    """
                )
                output_box = gr.Markdown(
                    value="Your summary will appear here after processing.",
                )
                gr.Markdown(
                    """
                    #### 💡 Tips
                    - Use a public article URL when possible.
                    - Europe PMC URLs with embedded PMCIDs give the best extraction.
                    - If the output looks short, try a different model.
                    """
                )

        run_btn.click(fn=summarize_article, inputs=[article_input, model_choice], outputs=output_box)

    return demo


if __name__ == "__main__":
    app = gradio_ui()
    app.launch(share=True, debug=True)

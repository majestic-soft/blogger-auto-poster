import datetime
import json
import os
import time
import requests
from google import genai
from google.genai import types

# --- Configuration & Environment Variables ---
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
UNSPLASH_ACCESS_KEY = os.environ.get("UNSPLASH_ACCESS_KEY", "")
BLOGGER_CLIENT_ID = os.environ["BLOGGER_CLIENT_ID"]
BLOGGER_CLIENT_SECRET = os.environ["BLOGGER_CLIENT_SECRET"]
BLOGGER_REFRESH_TOKEN = os.environ["BLOGGER_REFRESH_TOKEN"]
BLOG_ID = os.environ["BLOG_ID"]

TOPICS_FILE = "topics.txt"
PUBLISHED_FILE = "published_topics.txt"

NOW = datetime.datetime.now(datetime.timezone.utc)
CURRENT_DATE = NOW.strftime("%B %d, %Y")
CURRENT_YEAR = str(NOW.year)


def get_client():
    return genai.Client(api_key=GEMINI_API_KEY)


def read_lines(filepath):
    if not os.path.exists(filepath):
        return []
    with open(filepath, "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]


def write_lines(filepath, lines):
    with open(filepath, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + ("\n" if lines else ""))


def generate_auto_topic(past_topics):
    client = get_client()
    avoid_list = "\n".join(f"- {t}" for t in past_topics[-50:]) if past_topics else "None yet"
    prompt = f"""
    Today's date is {CURRENT_DATE}.
    Suggest ONE specific, problem-driven blog topic for MajesticSoft (majesticsoft.in),
    a digital engineering, workflow automation, and BPO partner serving businesses
    in the US, UK, and European Union.

    Target Audience & Angle:
    - Strictly target founders, CTOs, product leads, and operations managers in the US, UK, and EU.
    - Focus on real {CURRENT_YEAR} operational and technical challenges:
      - Mobile and web app performance, scalability, user onboarding, and retention
      - Practical AI and RPA workflow automation (eliminating manual bottlenecks and errors)
      - Data security, GDPR/compliance readiness, and reliable QA for global teams
      - Solving engineering capacity gaps and managing distributed BPO/financial operations
      - Technical SEO and conversion strategy in competitive Western markets
    - STRICTLY AVOID cost guides, pricing breakdowns, "how much does X cost", or cheap outsourcing topics.
    - NEVER generate India-local topics or mention INR.
    - If you include a year, use {CURRENT_YEAR}. NEVER mention 2023, 2024, or 2025.

    Do NOT repeat or closely duplicate any of these already published topics:
    {avoid_list}

    Return ONLY the topic title as a single plain-text line (no quotes, no numbering).
    """
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.8,
        ),
    )
    return response.text.strip().strip('"').strip("'")


def generate_post(topic):
    client = get_client()
    prompt = f"""
    Today's date is {CURRENT_DATE}.
    You are a Senior Technology & Operations Lead at MajesticSoft (majesticsoft.in).
    Write a practical, human-sounding blog post about: "{topic}".

    Target Audience & Positioning:
    - Write directly to founders, CTOs, and operations leaders in the US, UK, and EU.
    - Focus on real-world execution, architecture trade-offs, GDPR/data security,
      time-zone collaboration, workflow reliability, and measurable business outcomes.
    - STRICT "NO COST" RULE: Do NOT write about cost savings, cheap outsourcing, budgets,
      or pricing tables unless the topic title explicitly asks for pricing. Never use INR.

    Human Writing Style (CRITICAL):
    - Write like an experienced practitioner talking to a peer—not like a textbook or brochure.
    - Start immediately with a concrete operational scenario, a common mistake, or a sharp observation.
      NEVER open with "In today's fast-paced digital world", "In the ever-evolving landscape", or generic definitions.
    - Vary sentence length. Mix short, direct sentences with deeper technical or operational explanations.
    - Discuss trade-offs, edge cases, and what actually breaks in production instead of generic pros/cons.
    - Use "we" and "our team" naturally where appropriate.
    - BANNED WORDS & PHRASES: Never use "delve", "tapestry", "game-changer", "unlock", "unleash",
      "seamless", "robust", "leverage", "crucial", "paramount", "elevate", "revolutionize",
      "navigate the complexities", or "In conclusion".

    Structure & Formatting:
    - Write from a {CURRENT_YEAR} perspective. Never refer to 2023, 2024, or 2025 as current.
    - Include at least one concrete example, mini-checklist, or practical HTML comparison <table>
      (focusing on technical/operational trade-offs, NOT pricing).
    - Keep paragraphs short (2 to 4 lines max) for easy reading.
    - Skip generic AI FAQ sections unless genuinely useful.
    - End with a natural final paragraph (no "Conclusion" heading) that briefly connects the topic
      to how MajesticSoft helps US, UK, and EU teams execute reliably, linking to https://www.majesticsoft.in/.
    - Target length: 850 to 1,100 words.

    Return ONLY a JSON object with these exact keys:
    - "title": Sharp, natural SEO title (under 65 characters, using {CURRENT_YEAR} only if relevant)
    - "image_query": A simple 2 to 3 word stock photo search query directly matching the topic
    - "content": Clean HTML body using <h2>, <h3>, <p>, <ul>, <li>, <table> tags
      (no <html>, <body>, or <h1> tags)
    - "labels": Array of 3 to 5 relevant Blogger category tags
    """

    models_to_try = ["gemini-3.8-flash", "gemini-3.5-flash-lite"]
    last_error = None

    for model_name in models_to_try:
        for attempt in range(1, 3):
            try:
                print(f"Generating post with {model_name} (attempt {attempt})...")
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=0.75,
                    ),
                )
                return json.loads(response.text)
            except Exception as e:
                last_error = e
                print(f"Model {model_name} failed on attempt {attempt}: {e}")
                time.sleep(5 * attempt)

    raise RuntimeError(f"All models failed to generate post. Last error: {last_error}")


def fetch_unsplash_image(query):
    if not UNSPLASH_ACCESS_KEY or not query:
        return None
    try:
        resp = requests.get(
            "https://api.unsplash.com/search/photos",
            params={"query": query, "per_page": 1, "orientation": "landscape"},
            headers={"Authorization": f"Client-ID {UNSPLASH_ACCESS_KEY}"},
            timeout=15,
        )
        resp.raise_for_status()
        results = resp.json().get("results", [])
        if not results:
            return None
        photo = results[0]
        return {
            "url": photo["urls"]["regular"],
            "alt": photo.get("alt_description") or query,
            "author": photo["user"]["name"],
            "author_url": photo["user"]["links"]["html"],
        }
    except Exception as e:
        print(f"Warning: Unsplash image lookup failed ({e}). Continuing without header image.")
        return None


def get_blogger_access_token():
    resp = requests.post(
        "https://oauth2.googleapis.com/token",
        data={
            "client_id": BLOGGER_CLIENT_ID,
            "client_secret": BLOGGER_CLIENT_SECRET,
            "refresh_token": BLOGGER_REFRESH_TOKEN,
            "grant_type": "refresh_token",
        },
        timeout=15,
    )
    if not resp.ok:
        raise RuntimeError(f"OAuth token refresh failed ({resp.status_code}): {resp.text}")
    return resp.json()["access_token"]


def publish_to_blogger(title, html_content, labels):
    access_token = get_blogger_access_token()
    url = f"https://www.googleapis.com/blogger/v3/blogs/{BLOG_ID}/posts/"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
    }
    payload = {
        "kind": "blogger#post",
        "title": title,
        "content": html_content,
        "labels": labels[:5] if labels else ["Technology", "Business Operations"],
    }
    resp = requests.post(
        url,
        params={"isDraft": "false"},
        headers=headers,
        json=payload,
        timeout=30,
    )
    if not resp.ok:
        raise RuntimeError(f"Blogger publish failed ({resp.status_code}): {resp.text}")
    return resp.json()


def main():
    topics = read_lines(TOPICS_FILE)
    published = read_lines(PUBLISHED_FILE)

    used_manual_queue = False
    if topics:
        topic = topics[0]
        used_manual_queue = True
        print(f"Using topic from {TOPICS_FILE}: {topic}")
    else:
        print(f"{TOPICS_FILE} is empty. Generating an automatic topic...")
        topic = generate_auto_topic(published)
        print(f"Auto-generated topic: {topic}")

    post_data = generate_post(topic)
    title = post_data["title"].strip()
    content = post_data["content"].strip()
    labels = post_data.get("labels", [])
    image_query = post_data.get("image_query", "")

    image = fetch_unsplash_image(image_query)
    if image:
        img_html = (
            f'<figure style="margin: 0 0 24px 0;">'
            f'<img src="{image["url"]}" alt="{image["alt"]}" '
            f'style="width:100%; height:auto; border-radius:8px;" />'
            f'<figcaption style="font-size:12px; color:#666; margin-top:6px;">'
            f'Photo by <a href="{image["author_url"]}?utm_source=majesticsoft&utm_medium=referral" '
            f'target="_blank" rel="noopener noreferrer">{image["author"]}</a> on Unsplash'
            f'</figcaption></figure>\n'
        )
        content = img_html + content

    result = publish_to_blogger(title, content, labels)
    print(f"Published successfully: {result.get('url')}")

    # Update files only after publishing succeeds
    if used_manual_queue:
        write_lines(TOPICS_FILE, topics[1:])

    published.append(topic)
    write_lines(PUBLISHED_FILE, published)
    print("Updated topic tracking files.")


if __name__ == "__main__":
    main()

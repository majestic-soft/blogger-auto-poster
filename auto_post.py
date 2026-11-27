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
      * Mobile and web app performance, scalability, user onboarding, and retention
      * Practical AI and RPA workflow automation (eliminating manual bottlenecks and errors)
      * Data security, GDPR/compliance readiness, and reliable QA for global teams
      * Solving engineering capacity gaps and managing distributed BPO/financial operations
      * Technical SEO and conversion strategy in competitive Western markets
    - STRICTLY AVOID cost guides, pricing breakdowns, "how much does X cost", or cheap outsourcing topics.
    - NEVER generate India-local topics or mention INR.
    - If you include a year, use {CURRENT_YEAR}. NEVER mention 2023, 2024, or 2025.

    Do NOT repeat or closely duplicate any of these already published topics:
    {avoid_list}

    Return ONLY the topic title as a single plain-text line (no quotes, no numbering).
    """
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.8,
        ),
    )
    return response.text.strip().strip('"')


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
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.75,
        ),
    )
    return json.loads(response.text)

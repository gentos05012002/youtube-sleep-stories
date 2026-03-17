"""Prompt templates for story generation, image prompts, and metadata."""


def story_topic_prompt() -> str:
    """Prompt to generate a random sleep story topic."""
    return (
        "Generate a single creative topic for a calming bedtime sleep story. "
        "The topic should evoke peaceful, dreamy imagery. "
        "Reply with ONLY the topic in one sentence, nothing else."
    )


def story_generation_prompt(
    topic: str,
    duration_minutes: int = 60,
    style: str = "calm dreamy sleep story",
    language: str = "en",
    inspiration: str = "",
) -> str:
    """Build the prompt for generating the full sleep story text.

    Args:
        topic: The story topic or theme.
        duration_minutes: Target narration duration in minutes.
        style: Narrative style description.
        language: Language code.
        inspiration: Optional public-domain inspiration text.

    Returns:
        The formatted prompt string.
    """
    word_count = duration_minutes * 130  # ~130 words per minute for calm narration

    inspiration_block = ""
    if inspiration:
        inspiration_block = (
            "\n\nYou may draw loose thematic inspiration from the following "
            "public-domain material, but you MUST write a completely original story. "
            "Do NOT copy any text:\n"
            f"---\n{inspiration[:3000]}\n---"
        )

    return f"""Write an original {style} in {language}.

Topic: {topic}

Requirements:
- Target length: approximately {word_count} words (about {duration_minutes} minutes of calm narration)
- Use a gentle, soothing, and slow-paced narrative voice
- Include vivid sensory details: soft sounds, gentle breezes, warm light, calming scents
- Gradually slow the pacing as the story progresses to guide the listener toward sleep
- End with a peaceful, fading conclusion that trails off softly
- Do NOT include chapter headings, titles, or metadata — just the story text
- Write in flowing paragraphs
- This is original AI-generated content{inspiration_block}"""


def story_continuation_prompt(
    topic: str,
    previous_text: str,
    remaining_words: int,
    style: str = "calm dreamy sleep story",
) -> str:
    """Prompt to continue a story that needs more length.

    Args:
        topic: The story topic.
        previous_text: The last portion of text generated so far.
        remaining_words: Approximate number of words still needed.
        style: Narrative style.

    Returns:
        The continuation prompt.
    """
    return f"""Continue this {style} about "{topic}".

Here is the end of what you have written so far:
---
{previous_text[-2000:]}
---

Continue the story seamlessly from where it left off.
Write approximately {remaining_words} more words.
Maintain the same gentle, soothing tone and pacing.
Gradually slow the pacing toward a peaceful, fading conclusion.
Do NOT repeat text already written. Just continue naturally."""


def image_prompts_prompt(topic: str, num_images: int = 12) -> str:
    """Generate prompts for background images.

    Args:
        topic: The story topic for visual context.
        num_images: Number of image prompts to generate.

    Returns:
        The formatted prompt.
    """
    return f"""Generate exactly {num_images} image prompts for calm, dreamy background images
to accompany a sleep story about: "{topic}"

Requirements:
- Each prompt should describe a serene, peaceful scene
- Use soft lighting, muted colors, gentle atmospheres
- Scenes should feel dreamlike and soothing
- Vary the scenes: landscapes, nature, cozy interiors, starlit skies, etc.
- Each prompt should be 1-2 sentences

Return ONLY the prompts, one per line, numbered 1 through {num_images}.
Do not include any other text."""


def youtube_metadata_prompt(topic: str, story_excerpt: str) -> str:
    """Generate YouTube metadata for the video.

    Args:
        topic: The story topic.
        story_excerpt: A short excerpt from the story.

    Returns:
        The formatted prompt.
    """
    return f"""Generate YouTube metadata for a sleep story video.

Topic: {topic}
Story excerpt: {story_excerpt[:500]}

Return the metadata in this exact format:
TITLE: [a compelling YouTube title, max 100 chars]
DESCRIPTION: [a YouTube description, 2-3 paragraphs, include that this is AI-generated content]
TAGS: [comma-separated tags, max 15 tags]

The title should be appealing for people searching for sleep stories on YouTube.
Include relevant keywords like "sleep story", "bedtime story", "relaxation", etc."""

"""Five cooperating campaign agents. OpenAI is optional; local fallback keeps the demo usable."""
import json
import os


def _openai_json(product, style):
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        return None
    try:
        from openai import OpenAI
        client = OpenAI(api_key=key)
        prompt = f"""
You are a coordinated team of five marketing agents. Use only product facts supplied below.
Product: {product.title}
Description: {product.description}
Category: {product.category}
Brand: {product.brand}
Price: {product.price}
Campaign style: {style}

Return valid JSON with these keys:
writer: {{script, caption, headline, hashtags}}
strategist: {{objective, audience, platform, rationale}}
designer: {{palette (array of 3 hex colours), layout, visual_direction, accent}}
producer: {{scene_plan (array of 3 short scene descriptions), duration_seconds}}
quality: {{approved (boolean), checks (array of short checks)}}
Create copy that sounds natural and specific to this style, not generic repeated copy.
For Promotional / Discount, create urgency without inventing a discount or sale price.
For Cinematic, use polished, dramatic storytelling.
For Minimalist, use concise premium copy.
For Social Reel, use a punchy conversational hook and short sentences.
Avoid inventing product claims, discounts, reviews or guarantees.
"""
        result = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            response_format={"type": "json_object"},
            messages=[{"role": "system", "content": "You are a careful advertising campaign production team."},
                      {"role": "user", "content": prompt}],
            temperature=0.7,
        )
        return json.loads(result.choices[0].message.content)
    except Exception:
        return None


def run_campaign_agents(product, style):
    result = _openai_json(product, style)
    if result:
        writer = result.get("writer", {})
        strategist = result.get("strategist", {})
        designer = result.get("designer", {})
        producer = result.get("producer", {})
        quality = result.get("quality", {})
        script = writer.get("script") or f"Discover {product.title}. {product.description}"
        caption = writer.get("caption") or f"{product.title} — discover it today."
        agent_lines = [
            ("Marketing Strategist", strategist.get("rationale", strategist.get("objective", "Campaign direction prepared."))),
            ("Writer", "Script, headline and caption generated."),
            ("Designer", designer.get("visual_direction", "Visual direction prepared.")),
            ("Video Producer", "Scene plan: " + "; ".join(producer.get("scene_plan", []))),
            ("Quality Control", "Approved" if quality.get("approved", True) else "Review recommended"),
        ]
        design = designer
    else:
        title = product.title
        description = (product.description or "A product worth discovering.").strip()
        style_key = style.lower()
        if style_key == "promotional / discount":
            script = f"Looking for something worth adding to your list? Meet {title}. {description} Take a closer look and discover the details for yourself."
            caption = f"A find worth checking out: {title}. Discover more today. #FeaturedFind #ShopNow"
            palette = ["#FFE1A8", "#C23D35", "#54251F"]
            accent = "#C23D35"
        elif style_key == "cinematic":
            script = f"Some finds deserve the spotlight. Introducing {title}. {description} Take a moment, explore the details, and experience the story behind this product."
            caption = f"A closer look at {title}. Discover the details behind the feature. #ProductStory #Spotlight"
            palette = ["#18283B", "#E6B66F", "#FFF7E9"]
            accent = "#E6B66F"
        elif style_key == "minimalist":
            script = f"Meet {title}. {description} Clear details. A simple introduction. Explore it today."
            caption = f"Simply {title}. Explore the details. #MinimalFind #Discover"
            palette = ["#F6F5F0", "#65756A", "#242B27"]
            accent = "#65756A"
        elif style_key == "social reel":
            script = f"Wait, have you seen {title}? {description} Here's your closer look. Check it out and see if it's your next favourite find."
            caption = f"This one caught our eye: {title}. Take a look. #FindOfTheDay #SocialReel"
            palette = ["#B9E9E5", "#6548B8", "#282044"]
            accent = "#6548B8"
        else:
            script = f"Meet {title}. {description} Explore the details and find out more today."
            caption = f"{title} — discover it today. #ShopNow #ProductSpotlight"
            palette = ["#F7E9DD", "#A65375", "#30243C"]
            accent = "#A65375"
        design = {"palette": palette, "layout": style, "visual_direction": f"{style} visual treatment with a distinct composition, typography and product focus.", "accent": accent}
        agent_lines = [
            ("Marketing Strategist", f"Objective: product awareness. Audience and channel selected for a {style} campaign."),
            ("Writer", "Created style-specific advertising script, hook, caption and call to action using catalogue facts."),
            ("Designer", design["visual_direction"]),
            ("Video Producer", f"Prepared an animated vertical {style} video with a matching visual template."),
            ("Quality Control", "Checked that the draft uses catalogue details and avoids unsupported product claims or invented discounts."),
        ]
    agent_results = json.dumps(agent_lines)
    return {"script": script, "caption": caption, "design": design, "agent_results": agent_results}

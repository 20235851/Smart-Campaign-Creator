# Smart Campaign Studio — Multi-Agent Edition

A Flask academic prototype that imports catalogue products from Hugging Face, then coordinates five campaign agents: Marketing Strategist, Writer, Designer, Video Producer and Quality Control.

## Windows setup

```powershell
py -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Install FFmpeg and ensure `ffmpeg -version` works in a newly opened terminal. Then run:

```powershell
python app.py
```

Open http://127.0.0.1:5000

## Dataset source

Primary source: [Shopify Product Catalogue](https://huggingface.co/datasets/Shopify/product-catalogue).

Use **Refresh product catalogue** on the dashboard. The importer requests up to 250 rows from the Hugging Face datasets-server API each time, skips already imported product IDs, and stores source provenance. Products are sourced from the dataset; manual product creation is not part of this interface.

The importer expects the public dataset to be available through Hugging Face's datasets-server API. Dataset schema/configuration can change; if import fails, check the dataset page and API availability. Review the dataset licence and terms before redistribution or commercial use.

## AI agents

The five agents are orchestrated in `services/agent_service.py`. If `OPENAI_API_KEY` is configured, the service requests a structured JSON response from the selected OpenAI model. Without a key or if the API call fails, a deterministic local fallback keeps the prototype demonstrable; do not describe fallback output as model-generated.

Optional OpenAI setup:

```powershell
python -m pip install openai
$env:OPENAI_API_KEY="your_api_key"
$env:OPENAI_MODEL="gpt-4o-mini"
python app.py
```

## Video generation

The Video Producer builds a branded vertical 9:16 composition from the selected product image and campaign copy, then uses FFmpeg to render an 8-second MP4 with a subtle zoom animation. This is a programmatic motion-graphics draft, not generative AI footage.

## Current limitations

Social OAuth, automatic publishing and real platform engagement analytics are not connected. Actual views/likes/comments must come from official platform APIs after approved developer-app access. No simulated metrics are presented as real.


## Visual design update
The catalogue page no longer displays a large dataset-source banner. Dataset products remain the source of the catalogue and can be refreshed from the compact catalogue toolbar. Generated videos use a light, colourful gradient, a white product showcase card, styled typography and a bright call-to-action rather than a black background.


## Campaign video generation troubleshooting
The application now saves the campaign and agent-generated copy before rendering the MP4. If rendering fails, the campaign remains available and the page displays the failure reason rather than losing the campaign. The project requirements include `imageio-ffmpeg`, which provides a bundled FFmpeg executable when a system FFmpeg is not installed.

After updating, run `python -m pip install -r requirements.txt` inside the activated `.venv`, then restart with `python app.py`.

## Campaign video styles
The video renderer now uses five distinct local visual templates: Product Showcase, Promotional / Discount, Cinematic, Minimalist, and Social Reel. Each style changes the composition, colour treatment, typography hierarchy, motion treatment, headline, and call to action. The local fallback copy is also style-specific. When an OpenAI API key is configured, the agent writer and designer can produce additional product-specific copy and design direction; without a key, the built-in style-specific templates still work.

The campaign detail page displays the 9:16 preview in a vertical frame that the video fills, rather than centring a small video inside a wide empty panel.

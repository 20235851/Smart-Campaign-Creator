import os
def generate_copy(p,style):
 key=os.getenv("OPENAI_API_KEY")
 if key:
  try:
   from openai import OpenAI
   r=OpenAI(api_key=key).chat.completions.create(model=os.getenv("OPENAI_MODEL","gpt-4o-mini"),messages=[{"role":"user","content":f"Write a short truthful video ad script and social caption. Product: {p.title}. Description: {p.description}. Category: {p.category}. Price: {p.price}. Style: {style}. Return SCRIPT: then CAPTION:."}])
   s=r.choices[0].message.content or ""
   if "CAPTION:" in s:
    a,b=s.split("CAPTION:",1); return a.replace("SCRIPT:","").strip(),b.strip()
  except Exception: pass
 return f"Meet {p.title}. {p.description} Discover this {p.category or 'product'} today.",f"{p.title} — discover it today. #ShopNow"

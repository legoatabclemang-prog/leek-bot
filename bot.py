# LEEK BOT - Vinted Bot Discord
# Meme principe que dans ta video : /recherche article:xxx -> 5 moins chers
# pip install -r requirements.txt

import os
import discord
from discord import app_commands
from discord.ext import commands
import aiohttp
import asyncio

TOKEN = os.getenv("DISCORD_TOKEN")

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)

VINTED_BASE = "https://www.vinted.fr"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
    "Accept": "application/json, text/plain, */*",
}

async def get_vinted_items(query: str, limit: int = 20):
    async with aiohttp.ClientSession(headers=HEADERS) as session:
        try:
            async with session.get(VINTED_BASE, timeout=10) as r:
                await r.text()
        except Exception:
            pass
        params = {
            "search_text": query,
            "order": "price_asc",
            "per_page": limit,
            "time": "0",
            "catalog_from": "0",
        }
        url = f"{VINTED_BASE}/api/v2/catalog/items"
        async with session.get(url, params=params, timeout=15) as resp:
            if resp.status != 200:
                return []
            data = await resp.json()
    items = []
    for it in data.get("items", []):
        try:
            price = float(it.get("price", {}).get("amount", 0))
            photo = ""
            if it.get("photo"):
                photo = it["photo"].get("url", "")
            elif it.get("photos"):
                photo = it["photos"][0].get("url", "")
            items.append({
                "title": it.get("title", "Sans titre"),
                "price": price,
                "photo": photo,
                "url": it.get("url", ""),
                "brand": it.get("brand_title", ""),
                "size": it.get("size_title", ""),
            })
        except Exception:
            continue
    items = sorted(items, key=lambda x: x["price"])[:5]
    return items

def is_pepite(price, all_prices):
    if not all_prices or len(all_prices) < 3:
        return False
    moyenne = sum(all_prices) / len(all_prices)
    return price <= moyenne * 0.6

@bot.event
async def on_ready():
    print(f"LEEK Bot connecte en tant que {bot.user}")
    try:
        synced = await bot.tree.sync()
        print(f"{len(synced)} commande(s) synchronisee(s)")
    except Exception as e:
        print(f"Erreur sync: {e}")

@bot.tree.command(name="recherche", description="Trouver les 5 annonces les moins cheres sur Vinted")
@app_commands.describe(article="Ex: nike tech, veste nike running, phenom elite...")
async def recherche(interaction: discord.Interaction, article: str):
    await interaction.response.defer(thinking=True)
    try:
        items = await get_vinted_items(article, limit=20)
    except Exception as e:
        await interaction.followup.send(f"Erreur Vinted, reessaie dans 30 sec.\n`{e}`")
        return
    if not items:
        await interaction.followup.send(f"Aucun resultat pour **{article}**\nEssaie : `nike tech`, `veste nike running`...")
        return
    all_prices = [i["price"] for i in items]
    await interaction.followup.send(f"Resultats pour `{article}` - 5 moins chers :")
    for idx, it in enumerate(items, start=1):
        pepite = is_pepite(it["price"], all_prices)
        badge = " PÉPITE" if pepite else ""
        embed = discord.Embed(
            title=f"#{idx} - {it['title']}{badge}",
            url=it["url"] if it["url"] else None,
            color=0x00FF88 if pepite else 0x5865F2,
            description=f"**{it['price']:.2f} €**\nMarque: {it['brand'] or '-'} | Taille: {it['size'] or '-'}\n[Voir l'annonce]({it['url']})"
        )
        if it["photo"]:
            embed.set_image(url=it["photo"])
        embed.set_footer(text="LEEK BOT - Vinted France - Trie par prix croissant")
        await interaction.followup.send(embed=embed)
        await asyncio.sleep(0.3)

@bot.tree.command(name="aide", description="Comment utiliser le bot")
async def aide(interaction: discord.Interaction):
    txt = (
        "**LEEK BOT - Mode d'emploi**\n\n"
        "`/recherche article:nike tech` -> les 5 moins chers\n"
        "`/recherche article:veste nike running` -> pareil\n\n"
        "PÉPITE = prix 40% sous la moyenne\n"
        "Verifie toujours taille + etat + photo reelle avant d'acheter"
    )
    await interaction.response.send_message(txt)

if __name__ == "__main__":
    if not TOKEN:
        print("Mets ton DISCORD_TOKEN dans les variables d'environnement / Secrets")
    else:
        bot.run(TOKEN)

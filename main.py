import os
from dotenv import load_dotenv
load_dotenv()
TOKEN= os.getenv("TOKEN")
import discord
from discord.ext import commands
from discord import app_commands
import re
import requests
from bs4 import BeautifulSoup
from discord.types import embed
import random
import asyncio


def load_players(filename="current_soccer_players.txt"):
    with open(filename, "r") as file:
        soccer_players = [line.strip().lower() for line in file if line.strip()]
    return soccer_players

def get_club(club_name):
    search_url = "https://www.transfermarkt.com/schnellsuche/ergebnis/schnellsuche?query=" + club_name

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36 Edg/138.0.0.0"
    }
    response = requests.get(search_url, headers=headers)
    soup = BeautifulSoup(response.content, 'html.parser')

    club_table = None
    for h2 in soup.find_all("h2", class_="content-box-headline"):
        if "Search results: Clubs" in h2.text:
            next_sibling = h2.find_next_sibling("div")
            if next_sibling:
                club_table = next_sibling.find("table")
            break

    club_row = None
    if club_table:
        first_tr = club_table.select_one("tbody > tr")
        if first_tr:
            club_row = first_tr.select_one('a[href*="/startseite/verein/"]')

    if not club_row:
        print("❌ Club not found in 'Clubs' section.")
        exit()

    # ✅ Final club URL
    club_url = "https://www.transfermarkt.com" + club_row['href']
    print("✅ Found Club:", club_row.text.strip())
    print("🔗 Club URL:", club_url)
    print(club_url)

    response = requests.get(club_url, headers=headers)
    soup = BeautifulSoup(response.content, 'html.parser')

    stats = {
        "name": soup.select_one(
            'h1[class="data-header__headline-wrapper data-header__headline-wrapper--oswald"]').text.split('\n')[
            -1].strip(),
        "stadium": soup.select_one('li.data-header__label:has(a[href*="/stadion/verein/"]) a').text.strip(),
        "playercount": re.search("Squad size:.*\s.*\s.*.content.*\s. .(.*?)<", str(soup)).group(1).strip(),
        "mValue": soup.select_one('a.data-header__market-value-wrapper').text.split('\n')[0].strip(),
        "country": re.search("League level:.*\s.*\s.*.alt=(.*?)class", str(soup)).group(1).replace('"', ' ').strip(),
        "Clubimage-url": re.search("profile-container.*\s.*.src=(.*?)title", str(soup)).group(1).replace('"',
                                                                                                         ' ').strip(),
        "Leagueimage-url": re.search("data-header__box__club-link.*\s.*\s.*\s. (.*?)1x", str(soup)).group(1).strip(),

    }

    print(stats['name'])
    return stats

async def get_player_data(player_name):
    def scrape():
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36"
        }
        search_url = f"https://www.transfermarkt.com/schnellsuche/ergebnis/schnellsuche?query={player_name}"
        response = requests.get(search_url, headers=headers)
        soup = BeautifulSoup(response.content, 'html.parser')
        player_row = soup.select_one('a[href*="/profil/spieler/"]')
        if not player_row:
            return None

        player_url = "https://www.transfermarkt.com" + player_row['href']
        response = requests.get(player_url, headers=headers)
        soup = BeautifulSoup(response.content, 'html.parser')

        name = soup.select_one('h1[class="data-header__headline-wrapper"]').text.split('\n')[-1].strip()
        image = soup.select_one('img[class="data-header__profile-image"]').attrs['src']
        marketvalue = soup.select_one('a[class="data-header__market-value-wrapper"]').text.split(' ')[0].strip()

        formatValue = marketvalue.split('.')[0].strip().replace('€', '').replace('m', '').replace('k', '')
        formatValue = int(formatValue) if formatValue.isdigit() else 0

        return {
            'name': name,
            'image': image,
            'marketvalue': marketvalue,
            'formatValue': formatValue
        }

    return await asyncio.to_thread(scrape)


async def higherLowerGame(interaction, player1dict, player2dict, playerList):
    embed = discord.Embed(title='Higher or Lower?', description='Guess the market value of the second player!',
                          color=discord.Color.gold())
    embed.add_field(name=player1dict['name'], value=f"💰 {player1dict['marketvalue']}", inline=True)
    embed.add_field(name=player2dict['name'], value="❓", inline=True)
    embed.set_thumbnail(url=player1dict['image'])
    embed.set_image(url=player2dict['image'])

    Higher = player2dict['formatValue'] >= player1dict['formatValue']

    class View(discord.ui.View):
        @discord.ui.button(label='Higher', style=discord.ButtonStyle.green, emoji='🔼')
        async def higher_button(self, interaction_button: discord.Interaction, button: discord.ui.Button):
            await interaction_button.message.delete()
            if Higher:
                await interaction_button.response.send_message("✅ Correct!", ephemeral=True)
                await self.continue_game(interaction_button, player2dict)
            else:
                await interaction_button.response.send_message("❌ Wrong! Game Over", ephemeral=True)

        @discord.ui.button(label='Lower', style=discord.ButtonStyle.red, emoji='🔽')
        async def lower_button(self, interaction_button: discord.Interaction, button: discord.ui.Button):
            await interaction_button.message.delete()
            if not Higher:
                await interaction_button.response.send_message("✅ Correct!", ephemeral=True)
                await self.continue_game(interaction_button, player2dict)
            else:
                await interaction_button.response.send_message("❌ Wrong! Game Over", ephemeral=True)

        async def continue_game(self, interaction_button, new_player1):
            next_name = random.choice(playerList)
            while next_name == new_player1['name'].lower():
                next_name = random.choice(playerList)
            new_player2 = await get_player_data(next_name)
            if new_player2:
                await higherLowerGame(interaction_button, new_player1, new_player2, playerList)

    view = View()
    await interaction.followup.send(embed=embed, view=view)

def print_Rumors():
    url = "https://www.transfermarkt.com/statistik/aktuellegeruechte"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36 Edg/138.0.0.0"
    }

    response = requests.get(url, headers=headers)
    soup = BeautifulSoup(response.content, 'html.parser')

    # Find the table rows
    rows = soup.select('table.items tbody tr')

    players = []

    for row in rows:
        cols = row.find_all('td')
        if len(cols) < 5:
            continue  # skip spacing rows

        try:

            name = cols[0].select_one('img[alt]').get('alt') if cols[0].select_one('img[alt]') else cols[0].text.strip()
            age = cols[4].text.strip()

            nation_img = cols[5].select_one('img')
            nationality = nation_img['alt'] if nation_img else "N/A"

            current_club_img = cols[6].select_one('img')
            current_club = current_club_img['alt'] if current_club_img else "N/A"

            # Interested club
            interested_club_img = cols[7].select_one('img')
            interested_club = interested_club_img['alt'] if interested_club_img else "N/A"

            # Probability
            probability = cols[12].text.strip()

            list = {
                "name": name,
                "age": age,
                "nationality": nationality,
                "current_club": current_club,
                "interested_club": interested_club,
                "probability": probability
            }
            players.append(list)

        except Exception as e:
            print("Error parsing row:", e)
            continue

    print(
        f"{'Name':<25} {'Age':<5} {'Nationality':<15} {'Current Club':<25} {'Interested Club':<25} {'Probability':<10}")
    print(
        '________________________________________________________________________________________________________________')
    for player in players:
        print(
            f"{player['name']:<25} {player['age']:<5} {player['nationality']:<15} {player['current_club']:<25} {player['interested_club']:<25} {player['probability']:<10}")

    return players


def get_transfermarkt(player_name):
    search_url = "https://www.transfermarkt.com/schnellsuche/ergebnis/schnellsuche?query=" + player_name

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36 Edg/138.0.0.0"
    }
    response = requests.get(search_url, headers=headers)
    soup = BeautifulSoup(response.content, 'html.parser')

    player_row = soup.select_one('a[href*="/profil/spieler/"]')

    if not player_row:
        return None

    print(player_row)

    player_url = "https://www.transfermarkt.com" + player_row['href']
    print(player_url)

    response = requests.get(player_url, headers=headers)
    soup = BeautifulSoup(response.content, 'html.parser')

    stats = {
        "name": soup.select_one('h1[class="data-header__headline-wrapper"]').text.split('\n')[-1].strip(),
        "number": soup.select_one('span[class="data-header__shirt-number"]').text.replace('#', '').strip(),
        "position": re.search("Main position.*\s.*.>(.*?)<", str(soup)).group(1).replace('"', ' '),
        "club": re.search("Current club:\s.*\s.*\s.*\s.*\s.*.alt=(.*?)height", str(soup)).group(1).replace('"', ' '),
        "nation": re.search("Citizenship:\s.*\s.*.alt=(.*?)class", str(soup)).group(1).replace('"', ' '),
        "image-url": soup.select_one('img[class="data-header__profile-image"]').attrs['src'],
        "Clubimage-url": re.search("srcset.*\s.(.*?)1x", str(soup)).group(1).strip(),
        "birthday": re.search("Date of birth.*\s.*\s.*\s.*.>(.*?)<", str(soup)).group(1).replace('"', ' '),


    }
    return stats

class Client(commands.Bot):
    async def on_ready(self):
        print('Logged on as {0}!'.format(self.user))
        print('------')

        try:
            guild = discord.Object(id=1392246644258377778)
            synced = await self.tree.sync(guild = guild)
            print (f"Synced {len(synced)} commands to guild {guild.id}")

        except Exception as e:
            print(e)

    async def on_message(self, message):
        if message.author == self.user:
            return
        if message.content.__contains__("twin"):
            await message.channel.send('wsg twin')

        if message.content.__contains__("neymar"):
            await message.channel.send('https://tenor.com/view/neymar-jr-neymar-gif-2235780270917907713')

        if message.content.__contains__("pedri"):
            await message.channel.send('https://tenor.com/view/pedri-pedri-love-pedri-fcb-fcb-fc-barcelona-gif-3075723030196890555')



intents = discord.Intents.all()
intents.message_content = True


client = Client(command_prefix='!', intents=intents)



GUILD_ID = discord.Object(id=1392246644258377778)

@client.tree.command(name='welcome', description = 'Welcome to the FIFA Bot!', guild = GUILD_ID)

async def welcome(interaction: discord.Interaction):

    embed = discord.Embed(title ='Commands', description = 'These are all possible commands: ', color = discord.Color.blue())
    embed.set_thumbnail(url="https://pngimg.com/uploads/fifa/fifa_PNG5.png")
    embed.add_field(name="🧍 /profile [player]",value="Returns a player’s profile", inline = False)
    embed.add_field(name="💸 /hol",value="Play higher or lower with the market value of players.", inline = False)
    embed.add_field(name="📌 /club [name]",value="Shows basic info about a club", inline = False)
    embed.add_field(name="📰 /rumors",value="Get a live list of the latest global football transfer rumors.", inline = False)

    await interaction.response.send_message(embed=embed)


@client.tree.command(name='profile', description="Returns a player's profile", guild=GUILD_ID)
async def player(interaction: discord.Interaction, player: str):
    await interaction.response.defer()  # Avoid timeout during scraping

    stats = get_transfermarkt(player)
    if not stats:
        await interaction.response.send_message(" ❌ Player not found")
        return

    embed = discord.Embed(
        title=f" {stats['name']} ({"#"+ stats['number']})",
        description='Profile: ',
        color=0x1a75ff
    )

    embed.set_thumbnail(url=stats['Clubimage-url'])
    embed.set_image(url=stats["image-url"])
    embed.add_field(name="Position: " + stats["position"],value="" ,inline=False)
    embed.add_field(name="Club: "+ stats["club"],value="", inline=False)
    embed.add_field(name="Nationality: "+stats["nation"],value="" ,inline=False)
    embed.add_field(name="Birthday: "+ stats["birthday"], value="",inline=False)


    await interaction.followup.send(embed=embed)

@client.tree.command(name='rumors', description="Returns live list of rumors", guild=GUILD_ID)
async def rumors(interaction: discord.Interaction):
    await interaction.response.defer()
    players = print_Rumors()


    header = f"{'Name':<20} {'Age':<4} {'Nation':<12} {'Current Club':<20} {'Interested Club':<20} {'Prob':<6}\n"
    divider = "-" * 90 + "\n"

    body = ""
    for player in players:
        row = f"{player['name'][:20]:<20} {player['age']:<4} {player['nationality'][:12]:<12} {player['current_club'][:20]:<20} {player['interested_club'][:20]:<20} {player['probability']:<6}\n"
        body += row

    message = f"```{header}{divider}{body}```"

    # Truncate if too long for Discord
    if len(message) > 2000:
        message = message[:1990] + "...\n```"

    await interaction.followup.send(content=message)

@client.tree.command(name='hol', description="Play Higher or Lower", guild=GUILD_ID)
async def hol(interaction: discord.Interaction):
    await interaction.response.defer()
    playerList = load_players()

    player1_name = random.choice(playerList)
    player2_name = random.choice(playerList)
    while player1_name == player2_name:
        player2_name = random.choice(playerList)

    player1 = await get_player_data(player1_name)
    player2 = await get_player_data(player2_name)

    if not player1 or not player2:
        await interaction.followup.send("❌ Failed to load players. Try again.")
        return

    await higherLowerGame(interaction, player1, player2, playerList)

@client.tree.command(name='club', description="Returns a club's info", guild=GUILD_ID)
async def club(interaction: discord.Interaction, club_name: str):
    await interaction.response.defer()  # Avoid timeout during scraping

    stats = get_club(club_name)
    if not stats:
        await interaction.response.send_message(" ❌ Player not found")
        return

    embed = discord.Embed(
        title=f" {stats['name']}",
        description='Club Info:',
        color=discord.Color.dark_purple()
    )

    embed.set_thumbnail(url=stats['Leagueimage-url'])
    embed.set_image(url=stats["Clubimage-url"])
    embed.add_field(name="Country: " ,value= stats["country"] ,inline=False)
    embed.add_field(name="Market Value: " ,value=stats["mValue"], inline=False)
    embed.add_field(name="Player count: ",value=stats["playercount"] ,inline=False)
    embed.add_field(name="Stadium: " , value=stats["stadium"],inline=False)

    await interaction.followup.send(embed=embed)


client.run(TOKEN)
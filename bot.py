import os
import discord
from discord.ext import commands
from discord.ui import Button, View, Modal, TextInput
from dotenv import load_dotenv
from flask import Flask
from threading import Thread

# ==================== NOVAS LINHAS ADICIONADAS ====================
# Configuração especial para Replit - Mantém o bot online
app = Flask('')

@app.route('/')
def home():
    return "🕊️ Pomba Bot está voando 24/7!"

def run():
    app.run(host='0.0.0.0', port=8080)

def keep_alive():
    t = Thread(target=run)
    t.start()
# ==================== FIM DAS NOVAS LINHAS ====================

# Carregar variáveis de ambiente
load_dotenv()

# Configurações do bot
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix='!', intents=intents)

# Variável global para o canal de mensagens
message_channel_id = None

class PombaModal(Modal, title='🕊️ Enviar Mensagem'):
    def __init__(self, anonymous: bool):
        super().__init__()
        self.anonymous = anonymous
        
        self.message_input = TextInput(
            label='Sua mensagem',
            placeholder='Digite sua mensagem aqui... (máx. 1000 caracteres)',
            style=discord.TextStyle.paragraph,
            max_length=1000,
            required=True
        )
        
        self.mention_input = TextInput(
            label='Menção (opcional)',
            placeholder='Digite @ para ver usuários, @here ou @everyone',
            style=discord.TextStyle.short,
            max_length=100,
            required=False
        )
        
        self.add_item(self.message_input)
        self.add_item(self.mention_input)

    async def on_submit(self, interaction: discord.Interaction):
        global message_channel_id
        
        if not message_channel_id:
            await interaction.response.send_message(
                "❌ Canal de destino não configurado! Use `!pombachannel` primeiro.",
                ephemeral=True
            )
            return
        
        # Obter o canal de destino
        channel = bot.get_channel(message_channel_id)
        if not channel:
            await interaction.response.send_message(
                "❌ Canal de destino não encontrado!",
                ephemeral=True
            )
            return
        
        # Processar a menção
        mention_text = ""
        if self.mention_input.value:
            input_value = self.mention_input.value
            
            # Verificar se é uma menção de usuário
            if input_value.startswith('@'):
                username = input_value[1:].strip().lower()
                
                # Buscar usuário pelo nome
                found_member = None
                for member in interaction.guild.members:
                    if member.name.lower().startswith(username) or (member.nick and member.nick.lower().startswith(username)):
                        found_member = member
                        break
                
                if found_member:
                    mention_text = found_member.mention
                else:
                    # Se não encontrou usuário, verifica se é @here ou @everyone
                    if input_value.lower() in ['@here', '@everyone', '@todos']:
                        if not interaction.user.guild_permissions.mention_everyone:
                            await interaction.response.send_message(
                                "❌ Você não tem permissão para mencionar @everyone ou @here!",
                                ephemeral=True
                            )
                            return
                        mention_text = input_value
                    else:
                        # Se digitou @ mas não encontrou usuário, mostra lista
                        members_list = []
                        for member in interaction.guild.members:
                            if member.name.lower().startswith(username) or (member.nick and member.nick.lower().startswith(username)):
                                members_list.append(f"{member.name} ({member.mention})")
                        
                        if members_list:
                            await interaction.response.send_message(
                                f"❌ Usuário não encontrado. Talvez você quis dizer:\n" + "\n".join(members_list[:5]),
                                ephemeral=True
                            )
                        else:
                            await interaction.response.send_message(
                                "❌ Usuário não encontrado. Digite apenas o nome sem @ ou use @here/@everyone",
                                ephemeral=True
                            )
                        return
            else:
                # Se não começou com @, trata como texto normal
                mention_text = input_value
        
        # Criar embed baseado no modo escolhido
        embed = discord.Embed(
            description=self.message_input.value,
            color=discord.Color.from_rgb(255, 182, 193),
            timestamp=discord.utils.utcnow()
        )
        
        if self.anonymous:
            embed.set_author(name="🕊️ Mensagem Anônima", icon_url=bot.user.display_avatar.url)
            embed.set_footer(text="🔒 Enviado anonimamente pela Pomba")
        else:
            embed.set_author(
                name=f"🕊️ Mensagem de {interaction.user.display_name}", 
                icon_url=interaction.user.display_avatar.url
            )
            embed.set_footer(text=f"👤 Entregue por {interaction.user.display_name}")
        
        # Enviar a mensagem com menção se aplicável
        if mention_text:
            await channel.send(content=mention_text, embed=embed)
        else:
            await channel.send(embed=embed)
        
        # Confirmar para o usuário
        confirmation_msg = f"✅ Sua mensagem foi enviada {'anonimamente 🎭' if self.anonymous else 'publicamente 👤'} pela Pomba!"
        if mention_text:
            confirmation_msg += f"\n📢 Com menção: {mention_text}"
        
        await interaction.response.send_message(confirmation_msg, ephemeral=True)

class PombaView(View):
    def __init__(self):
        super().__init__(timeout=None)
    
    @discord.ui.button(label='Enviar Anonimamente', style=discord.ButtonStyle.red, emoji='🕊️', custom_id='pomba_anon_button')
    async def anonymous_button(self, interaction: discord.Interaction, button: Button):
        modal = PombaModal(anonymous=True)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label='Enviar com Meu Nome', style=discord.ButtonStyle.green, emoji='👤', custom_id='pomba_public_button')
    async def public_button(self, interaction: discord.Interaction, button: Button):
        modal = PombaModal(anonymous=False)
        await interaction.response.send_modal(modal)

@bot.event
async def on_ready():
    print(f'✅ Minha Pomba {bot.user} está online e pronta para voar!')
    print(f'📋 Adicionando visualizações persistentes...')
    
    # Adicionar a view persistente
    bot.add_view(PombaView())
    
    # Definir status personalizado
    await bot.change_presence(
        activity=discord.Activity(
            type=discord.ActivityType.watching,
            name="mensagens com 🕊️"
        )
    )
    
    print(f'🚀 Pomba pronta para entregar mensagens!')

@bot.command()
@commands.has_permissions(administrator=True)
async def minhapomba(ctx):
    """Comando para enviar a mensagem inicial com os botões"""
    embed = discord.Embed(
        title="🕊️ Minha Pomba - Sistema de Mensagens",
        description="Deixe a pomba levar sua mensagem!\n\n"
                   "🕊️ **Enviar Anonimamente**: Ninguém saberá quem enviou\n"
                   "👤 **Enviar com Meu Nome**: Todos verão seu nome\n"
                   "📢 **Menções**: Digite @ + nome para mencionar usuários\n\n"
                   "**Como mencionar:**\n"
                   "• Digite `@nome` para mencionar alguém\n"
                   "• Digite `@here` para online\n"
                   "• Digite `@everyone` para todos\n\n"
                   "Clique em um dos botões abaixo para começar!",
        color=discord.Color.from_rgb(255, 182, 193)
    )
    
    embed.set_footer(text="Minha Pomba - Entregando suas mensagens com cuidado")
    
    await ctx.send(embed=embed, view=PombaView())

@bot.command()
@commands.has_permissions(administrator=True)
async def pombachannel(ctx, channel_id: int = None):
    """Define o canal onde as mensagens serão enviadas"""
    global message_channel_id
    
    if channel_id:
        message_channel_id = channel_id
        await ctx.send(f"🕊️ Canal de destino definido para: {channel_id}")
    else:
        # Se não fornecer ID, usa o canal atual
        message_channel_id = ctx.channel.id
        await ctx.send(f"🕊️ Canal de destino definido para este canal: {ctx.channel.mention}")
    
    print(f"Canal de mensagens definido: {message_channel_id}")

@bot.command()
async def pombastatus(ctx):
    """Mostra o status atual da Pomba"""
    global message_channel_id
    
    embed = discord.Embed(
        title="🕊️ Status da Minha Pomba",
        color=discord.Color.from_rgb(255, 182, 193)
    )
    
    if message_channel_id:
        channel = bot.get_channel(message_channel_id)
        channel_info = f"✅ {channel.mention}" if channel else f"❌ Canal não encontrado (ID: {message_channel_id})"
    else:
        channel_info = "❌ Não configurado - Use `!pombachannel`"
    
    embed.add_field(name="📨 Canal de Mensagens", value=channel_info, inline=False)
    embed.add_field(name="🎯 Como Usar Menções", 
                   value="Digite `@nome` no campo de menção\nO bot encontrará automaticamente o usuário!", 
                   inline=False)
    embed.add_field(name="📋 Comandos", 
                   value="`!minhapomba` - Ativa o sistema\n`!pombachannel [id]` - Define o canal\n`!pombastatus` - Mostra status", 
                   inline=False)
    
    embed.set_footer(text="Minha Pomba - Sempre à disposição!")
    
    await ctx.send(embed=embed)

# ==================== MODIFICAÇÃO FINAL ====================
# Executar o bot
if __name__ == "__main__":
    keep_alive()  # Esta linha foi adicionada para manter o bot vivo
    token = os.getenv('DISCORD_TOKEN')
    if not token:
        print("❌ Token não encontrado! Verifique o arquivo .env")
    else:
        bot.run(token)
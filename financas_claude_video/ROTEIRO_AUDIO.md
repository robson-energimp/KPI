# Roteiro de áudio: "O Claude junta minhas contas sozinho, todo dia"

**Formato:** Reels 9:16 · **duração:** 88 s · **vídeo:** `claude_financas_reels.mp4`
**Tom:** conversa entre amigos, energia alta no começo e calma e firme no bloco de segurança.
**Dica de gravação:** grave cada bloco num arquivo separado (B1.wav, B2.wav…). Fica bem mais fácil encaixar na timeline. Se a fala sobrar, corte palavras: não acelere o áudio.

---

### B1 · 0:00 – 0:06 · GANCHO
**Na tela:** apps de banco flutuando e a enquete "Quantos apps de banco você abre?"
> "Conta num banco, cartão no outro, investimento num terceiro… E no fim do mês você nem sabe quanto tem de verdade, né?"

*(Ênfase em "de verdade". Faça uma micro pausa antes.)*

### B2 · 0:06 – 0:11 · PROMESSA
**Na tela:** os apps voam e viram um painel só.
> "Então eu coloquei o Claude pra juntar tudo. Sozinho. Todo dia."

*(Três frases curtas, com uma pausa entre cada uma.)*

### B3 · 0:11 – 0:22 · JÁ EXISTE PRONTO?
**Na tela:** os 4 cartões de ✕ e ✓.
> "Primeira coisa que eu fui ver: isso já existe pronto no Claude? Conector oficial de Open Finance aqui do Brasil… ainda não tem. Existem conectores de finanças de terceiros, mas focados lá fora. Só que a comunidade já criou servidores MCP pra Pluggy, e o Claude Code tem tarefas agendadas na nuvem. Juntando as duas coisas, dá pra montar."

### B4 · 0:22 – 0:34 · COMO OS DADOS VIAJAM
**Na tela:** o fluxo bancos → Open Finance → Pluggy → MCP → Claude → dashboard.
> "Funciona assim: você autoriza seus bancos pelo Open Finance, que é regulado pelo Banco Central. A Pluggy junta todos numa API só. O MCP é a tomada que liga isso ao Claude. E o Claude soma, categoriza e monta o seu dashboard."

### B5 · 0:34 – 0:42 · AGENDAMENTO
**Na tela:** o relógio gira até 7h, o comando aparece sendo digitado e surge o selo "Tarefa agendada".
> "E aqui tá o pulo do gato: uma tarefa agendada. Todo dia às sete da manhã ele sincroniza e atualiza tudo. Eu não aperto nada."

### B6 · 0:42 – 1:02 · SEGURANÇA *(o bloco mais importante, fale devagar)*
**Na tela:** o escudo e os itens 1 a 6, um a cada 3 segundos.
> **(0:42)** "Agora a parte que importa: segurança."
> **(0:44)** "Um: o acesso é por consentimento do Open Finance. Você autoriza no app do banco e revoga quando quiser. A senha do banco não passa pelo Claude."
> **(0:47)** "Dois: só leitura. Ele consulta saldo e extrato. Nada de Pix, nada de transferência."
> **(0:50)** "Três: as chaves da Pluggy ficam guardadas como segredo do ambiente. Nunca no chat, nunca no GitHub."
> **(0:53)** "Quatro: rede fechada. O ambiente só conversa com o que você liberar."
> **(0:56)** "Cinco: o dashboard nasce privado. Compartilhar é escolha sua."
> **(0:59)** "E seis: MCP da comunidade? Lê o código antes e trava a versão."

### B7 · 1:02 – 1:11 · NUVEM OU WINDOWS
**Na tela:** as duas colunas com o selo VS no meio.
> "E dá pra rodar de dois jeitos. Na nuvem, roda mesmo com o PC desligado. No Windows, pelo Claude Desktop, ele acessa seus arquivos, mas o computador precisa estar ligado. Lá, guarda as chaves no cofre de credenciais do Windows e deixa o BitLocker ativo."

### B8 · 1:11 – 1:20 · RESULTADO
**Na tela:** o dashboard com o total subindo, as barras por conta e a rosca de gastos.
> "O resultado é esse: patrimônio consolidado, cada conta, gastos do mês. Tudo numa tela, todo dia de manhã."

### B9 · 1:20 – 1:28 · FECHAMENTO
**Na tela:** "Suas finanças, num lugar só.", a frase "Sem abrir 5 apps" sendo digitada e os botões Salvar e Enviar.
> "Suas finanças num lugar só, sem precisar abrir cinco apps. Se curtiu a ideia, salva pra montar o seu e manda pra aquele amigo que vive pulando de app em app."

---

## Legenda do post (sugestão)
Eu tinha conta, cartão e investimento espalhados em vários apps 😵‍💫
Agora o Claude sincroniza tudo pelo Open Finance (via Pluggy) e me entrega um dashboard consolidado **todo dia às 7h**, sozinho.

🔒 Consentimento revogável · somente leitura · chaves guardadas como segredo · dashboard privado

🔖 Salva pra montar o seu.
📤 Manda pra quem vive pulando de app de banco em app de banco.

#OpenFinance #FinançasPessoais #ClaudeAI #InteligenciaArtificial #Automação #Pluggy #ControleFinanceiro

## Ideias de interação no Instagram
- **Stories, antes do Reels:** use a figurinha de enquete "Quantos apps de banco você usa? 1–2 / 3+". É a mesma pergunta da cena 1.
- **Fixe o 1º comentário com uma pergunta aberta:** "E você, como acompanha suas contas hoje: app por app ou planilha?". Isso gera conversa sem soar como venda.
- **Capa do Reels:** use o frame do dashboard (0:75), que é o que mais chama atenção no feed.
- **Trilha:** coloque uma música instrumental baixa (−18 dB) por baixo da voz, pela biblioteca do próprio Instagram.

## Checagem de fatos (pesquisa de dez/2026)
- **Não há conector oficial** da Anthropic para Open Finance Brasil. Existem MCPs **da comunidade** para a Pluggy (não oficiais: revise o código antes de usar).
- No diretório do Claude existem conectores de finanças de terceiros (ex.: Era, PocketSmith), com foco fora do Brasil.
- **As tarefas agendadas na nuvem** (Claude Code) rodam na infraestrutura da Anthropic, com intervalo mínimo de 1 h e limite diário de execuções por plano.
- **As tarefas agendadas no Desktop** rodam na sua máquina e exigem o computador ligado com o app aberto.
- **Segredos de rede** do ambiente na nuvem ficam fora da máquina da sessão: o proxy injeta a chave nas requisições.
- Os valores do dashboard no vídeo são **ilustrativos**.

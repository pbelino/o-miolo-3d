"""Gera a vitrine (miniaturas) e o assets/catalogo.md a partir do acervo.

Uso: python3 lib/catalogo.py            -> miniaturas + catálogo
     python3 lib/catalogo.py --so-texto -> só o catálogo (rápido, sem render)
Para registrar uma peça/cenário novo: adicione uma linha em PECAS ou CENARIOS e rode de novo.
"""
# ---------------------------------------------------------------------------------------------
# PARA QUE SERVE
# O acervo 3D (lib/hype3d.py) é grande. Em vez de o Claude ler todo o código a cada vídeo (gasta
# tokens), ele lê assets/catalogo.md: uma tabela com o nome, a chamada e a miniatura de cada item.
# Este script gera esse catálogo e as miniaturas (assets/vitrine/*.png) a partir das listas abaixo.
#
# Precisa do Blender como módulo Python (bpy) para as miniaturas: só roda na nuvem (sessão do Claude).
# ---------------------------------------------------------------------------------------------
import os, sys, math
aqui = os.path.dirname(os.path.abspath(__file__)); raiz = os.path.dirname(aqui)   # aqui = .../lib ; raiz = pasta do repositório
sys.path.insert(0, aqui)   # sys.path = lista de pastas onde o Python procura módulos (como as "References" de um projeto)
import sons as S           # importa lib/sons.py com o apelido S (usado para pegar DESCRICAO dos sons)

# PECAS, CENARIOS e ELEMENTOS são o "banco de dados" do catálogo.
# Cada valor é uma TUPLA (a, b, c): ("código que desenha a miniatura", "assinatura para o cena.py", "descrição").

# nome: (chamada para miniatura, assinatura, descrição)
PECAS = {
    'drone_show': ("drone_show((0,0,0), esc=2.5)", "drone_show(loc, esc=1.0) -> (raiz, luz)", "drone de show de luzes (quadricóptero) com LED laranja embaixo; cores(luz, ...) troca a cor do LED (drones, réveillon, show de luzes, formação)"),
    'foguete_starship': ("foguete_starship((0,0,0), esc=0.28)", "foguete_starship(loc, esc=1.0) -> (raiz, chama, pinos)", "propulsor reutilizável em pé (~10 m, pivô na base), sem pernas, aletas em grade e 2 pinos laranja nas laterais ±y (z ~ 9,45); chama nasce em escala 0 (Starship, SpaceX, foguetes, pouso)"),
    'torre_captura': ("torre_captura((0,0,0), esc=0.24)", "torre_captura(loc, esc=1.0, alt=14.0, z_bracos=9.6) -> (raiz, braco_a, braco_b)", "torre de lançamento em treliça com 2 braços (hashis) para +x; braços abertos ±35° em z, fechados 0 seguram o foguete em x ~ 3,1 (Starship, captura, lançamento)"),
    'petroleiro': ("petroleiro((0,0,0), esc=0.2)", "petroleiro(loc, esc=1.0) -> raiz", "petroleiro (~30 m, comprimento em x, proa em +x), convés com tanques e ponte creme na popa; fundo do casco visível de baixo d'água (petróleo, Ormuz, frete)"),
    'mina_naval': ("mina_naval((0,0,0), esc=1.0)", "mina_naval(loc, esc=1.0) -> (raiz, sensor)", "mina de fundo de influência (sem chifres) com anel de sensores laranja; anime o sensor quando ela sente o navio (minas, Ormuz, guerra explicada)"),
    'aviao': ("aviao((0,0,0), esc=0.35, aberto=True)", "aviao(loc, esc=1.0, aberto=False, fileiras=10) -> (raiz, poltronas)", "avião de passageiros (~12 m, nariz em +x); aberto=True mostra a cabine com fileiras de 4 poltronas para colorir por lote/preço (passagem, voo, aviação)"),
    'submarino': ("submarino((0,0,1.4), esc=0.25)", "submarino(loc, esc=1.0) -> (raiz, helice, reator)", "submarino (~16 m, proa em +x) com vela, lemes em cruz, hélice (girar eixo=0) e escotilha laranja do reator (submarino nuclear, marinha, fundo do mar)"),
    'conteiner': ("conteiner((0,0,0), 'destaque', 0.5)", "conteiner(loc, cor='cinza', esc=1.0, rot_z=0) -> (raiz, corpo)", "contêiner de navio (6 m, comprimento em x) com nervuras e portas em +x; anime a cor do corpo (porto, importação, frete, comércio exterior)"),
    'navio': ("navio((0,0,0), esc=0.18)", "navio(loc, esc=1.0) -> raiz", "navio porta-contêiner (~34 m, comprimento em x, proa em +x) com contêineres no convés; mova a raiz para atracar/zarpar (porto, exportação, frete)"),
    'guindaste': ("guindaste((0,0,0), esc=0.15)", "guindaste(loc, esc=1.0) -> (raiz, gancho)", "guindaste de cais com lança sobre a água (+y); mova o gancho (filho da raiz) e prenda um contêiner nele (porto, carga e descarga)"),
    'brinquedo': ("brinquedo((0,0,0), esc=1.2)", "brinquedo(loc, esc=1.0, cor='destaque') -> (raiz, corpo)", "robozinho de brinquedo de frente para -y (produto importado, preço, consumo, Natal)"),
    'freezer': ("freezer((0,0,0))", "freezer(loc, esc=1.0) -> (raiz, vidro, produtos)", "freezer horizontal com tampa de vidro e produtos; cores no vidro = temperatura"),
    'central': ("central((0,0,0))", "central(loc) -> (raiz, tela)", "armário de controle com tela e LEDs (sistema industrial, automação)"),
    'termometro': ("termometro((0,0,0))", "termometro(loc, esc=1.0) -> (raiz, base)", "termômetro de pé; anime base.scale z (0.25 frio → 1 quente)"),
    'pessoa': ("pessoa((0,0,0))", "pessoa(loc, cor_corpo='amarelo', esc=1.0)", "personagem genérico (cliente, funcionário)"),
    'hacker': ("hacker((0,0,0))", "hacker(loc)", "personagem de capuz escuro (invasor, golpista)"),
    'carteira': ("carteira((0,0,0), 'destaque')", "carteira(loc, cor)", "carteira de dinheiro/cripto; filho [0] é o corpo (use em piscar)"),
    'antena': ("antena((0,0,0))", "antena(loc) -> (raiz, ondas)", "torre com ondas de sinal (internet, conexão)"),
    'cofre': ("cofre((0,0,0))", "cofre(loc, esc=1.0) -> (raiz, porta)", "cofre com porta animável (girar porta.rotation_euler z)"),
    'cadeado': ("cadeado((0,0,0))", "cadeado(loc, esc=1.0)", "segurança, bloqueio"),
    'chave': ("chave((0,0,0.3))", "chave(loc)", "aprovação, acesso"),
    'moeda': ("moeda((0,0,0.3))", "moeda(loc, deitada=False)", "uma moeda dourada"),
    'pilha_moedas': ("pilha_moedas((0,0,0), 8)", "pilha_moedas(loc, n) -> lista", "pilha de moedas (dinheiro guardado)"),
    'pedestal': ("pedestal((0,0), 'destaque_escuro')", "pedestal(loc, cor, r=2.2)", "base redonda para destacar um conceito"),
    'arvore': ("arvore((0,0), 1.0, 'pinho'); arvore((1.8,0.5), 1.0, 'copa')", "arvore(loc, esc, tipo='pinho' ou 'copa')", "vegetação (cenários externos)"),
    'pedra': ("pedra((0,0), 1.5)", "pedra(loc, esc)", "detalhe de cenário"),
    'torre_linha': ("torre_linha((0,0,0))", "torre_linha(loc, esc=1.0)", "torre de transmissão; pontos de cabo em (x ± 0.75*esc, y, 2.75*esc) (energia, apagão, linhas)"),
    'subestacao': ("subestacao((0,0,0))", "subestacao(loc, esc=1.0) -> (raiz, disjuntor)", "subestação compacta: cerca, 2 transformadores, pórtico e disjuntor; disjuntor laranja = desarmou (corte de carga)"),
    'casa': ("casa((0,0,0), 1.5)", "casa(loc, esc=1.0) -> (raiz, janela)", "casinha de bairro com janela que acende/apaga (consumo, bairros, cidade)"),
    'usina': ("usina((0,0,0))", "usina(loc, esc=1.0) -> (raiz, luz)", "usina geradora genérica sem fumaça; luz de status (frio = gerando, alerta = falha)"),
    'placa': ("placa('Quente', (0,0,0.3), tam=0.3)", "placa(texto, loc, tam=0.32)", "plaqueta com texto presa num objeto; loc z é o CENTRO. Solta no chão, sobe sozinha para não afundar no piso; prefira pôr acima do objeto (ex.: z = altura do objeto + 0.3)"),
    'seta': ("seta((0,0,0.2))", "seta(loc, comp=1.6, rot_z=0, cor='cinza_claro')", "seta deitada: vento, corrente, direção (rot_z em graus)"),
    'nuvem': ("nuvem((0,0,1))", "nuvem(loc, esc=1.0, cor='cinza_claro')", "nuvem low-poly (chuva, clima)"),
    'gotas': ("gotas((0,0,0.3))", "gotas(loc, n=6) -> lista", "gotas de chuva para cair de uma nuvem"),
    'globo': ("globo((0,0,1.5))", "globo(loc, r=1.5)", "planeta com oceano e continentes (girar rotation_euler z)"),
    'satelite': ("satelite((0,0,0.6))", "satelite(loc, esc=1.0)", "satélite/telescópio com painéis; filho [0] é o corpo"),
    'celular': ("celular((0,0,0))", "celular(loc, esc=1.0) -> (raiz, tela)", "smartphone em pé de frente para a câmera; anime a tela (sinal, mensagem, app)"),
    'servidor': ("servidor((0,0,0))", "servidor(loc, esc=1.0) -> (raiz, luz)", "rack de servidor (nuvem, datacenter); anime a luz: frio = ok, destaque = carga, alerta = falha"),
    'satelite_dtc': ("satelite_dtc((0,0,0.8))", "satelite_dtc(loc, esc=1.0) -> (raiz, antena)", "satélite de celular direto (Starlink): antena plana grande embaixo + painéis; antena é o destaque"),
    'sonda': ("sonda((0,0,1.2), esc=0.8)", "sonda(loc, esc=1.0) -> (raiz, prato)", "sonda de espaço profundo (Voyager): prato grande apontando para -y, hastes; prato é o destaque"),
    'parabolica': ("parabolica((0,0,0), esc=0.7)", "parabolica(loc, esc=1.0, inclina=50) -> (raiz, prato)", "antena parabólica gigante de solo (rastreio de sondas, rádio-telescópio); prato inclinado para o céu"),
    'camera_estadio': ("camera_estadio((0,0,1))", "camera_estadio(loc, esc=1.0) -> (raiz, lente)", "câmera de rastreamento pendurada por uma haste; lente laranja apontando para -y (estádio, vigilância, medição)"),
    'bola_sensor': ("bola_sensor((0,0,1.2))", "bola_sensor(loc, r=1.0) -> (raiz, nucleo)", "bola de gomos separados com sensor laranja visível no centro (futebol, tecnologia no esporte)"),
    'processador': ("processador((0,0,0), esc=1.2)", "processador(loc, esc=1.0) -> (raiz, nucleo)", "chip de IA deitado (GPU): placa com pinos, núcleo laranja e memórias; anime o núcleo (cores/piscar)"),
    'galaxia': ("galaxia((0,0,1.2), r=2.2)", "galaxia(loc, r=6.0, inclina=60) -> (raiz, nucleo)", "galáxia espiral: núcleo creme e dois braços de pontinhos (astronomia, distâncias, supernovas)"),
    'estrela_dupla': ("estrela_dupla((-1,0,1.2), esc=0.8)", "estrela_dupla(loc, esc=1.0) -> (raiz, ana, vizinha, fluxo)", "anã branca com disco + estrela vizinha grande e trilha de gás entre elas; fluir(fluxo, t0, t1) faz o gás correr"),
    'explosao': ("r_,_,_ = explosao((0,0,1.2), r=1.2); r_.scale=(1,1,1)", "explosao(loc, r=2.4) -> (raiz, nucleo, cacos)", "supernova/estouro: bola laranja com cacos; nasce invisível, use estourar(raiz, t)"),
    'missil': ("missil((0,0,0.8), esc=1.0)", "missil(loc, esc=1.0) -> (raiz, ponta)", "míssil de cruzeiro deitado apontando para +x, ponta laranja (defesa, guerra explicada, radar)"),
    'quasar': ("quasar((0,0,1.2), esc=0.8)", "quasar(loc, esc=1.0) -> (raiz, disco)", "buraco negro com disco de gás laranja e dois jatos (quasar, buracos negros, astronomia)"),
    'carro': ("carro((0,0,0), 1.0, 'cinza')", "carro(loc, esc=1.0, cor='cinza') -> (raiz, freio)", "carro de passeio, frente para +y, luz de freio na traseira (-y); cores(freio, ...) acende/apaga (trânsito, estrada, engarrafamento)"),
    'caminhao': ("caminhao((0,0,0), esc=0.8)", "caminhao(loc, esc=1.0, rot_z=0) -> (raiz, bau)", "caminhão baú, frente para +x (frete, diesel, entrega, logística)"),
    'corte_gramado': ("corte_gramado((0,0,0), esc=0.8)", "corte_gramado(loc, esc=1.0) -> (raiz, camadas)", "corte do gramado sintético: cascalho com drenos, manta, areia, cortiça e fios verdes; camadas em dict"),
    'calendario': ("calendario((0,0,0), esc=0.8)", "calendario(loc, esc=1.0, ano='2026') -> (raiz, folhas)", "calendário de pé num cavalete com 12 folhas (JAN na frente, DEZ laranja atrás); arrancar_folha(folhas[i], t) vira o mês (fim de ano, prazos, tempo)"),
    'ampulheta': ("ampulheta((0,0,0), esc=0.8)", "ampulheta(loc, esc=1.0) -> (raiz, cima, baixo)", "ampulheta com areia laranja; anime cima.scale 1->0 e baixo.scale 0->1, vire a raiz (tempo, prazo, espera)"),
    'bateria': ("r_,b_ = bateria((0,0,0), esc=1.0); b_.scale=(1,1,0.7)", "bateria(loc, esc=1.0) -> (raiz, carga)", "bateria gigante de rede (contêiner BESS) com medidor de carga laranja na frente; anime carga.scale z (0.05 vazia -> 1 cheia) (energia, armazenamento, solar)"),
    'painel_solar': ("painel_solar((0,0,0), esc=1.4)", "painel_solar(loc, esc=1.0) -> (raiz, vidro)", "painel solar inclinado virado para a câmera (energia solar, telhado, usina solar)"),
    'turbina_eolica': ("turbina_eolica((0,0,0), esc=0.6)", "turbina_eolica(loc, esc=1.0) -> (raiz, rotor)", "aerogerador de 3 pás virado para a câmera; girar(rotor, t0, t1, voltas) gira as pás (vento, eólica, Nordeste)"),
    'mesa_trabalho': ("mesa_trabalho((0,0,0), esc=1.0)", "mesa_trabalho(loc, esc=1.0) -> (raiz, tela)", "mesa de escritório com monitor e cadeira vazia; anime a tela (grafite = desligada, frio = ligada) (trabalho, CLT, home office)"),
    'sol': ("sol((0,0,1.2), r=0.6)", "sol(loc, r=0.7) -> raiz", "sol low-poly creme com raios; mova a raiz para fazer o arco do dia (meio-dia, solar, horário)"),
    'tornado': ("tornado((0,0,0), esc=0.6)", "tornado(loc, esc=1.0) -> (raiz, funil)", "funil de tornado com nuvem-mãe escura e poeira na base; girar(funil, t0, t1, voltas, eixo=2) e mova a raiz (tempestade, clima extremo, vento)"),
    'arvore_solta': ("arvore_solta((0,0,0), esc=1.2)", "arvore_solta(loc, esc=1.0, nome='arv', tipo='copa') -> raiz", "árvore animável (pivô na base); tombar(arv, t, direcao_graus) derruba para um lado (tornado, ventania, desmatamento)"),
    'piscina': ("piscina((0,0,0), esc=0.5)", "piscina(loc, esc=1.0) -> (raiz, agua)", "piscina em corte; anime agua.scale z (0.02 vazia, 1 cheia) (água, peso, construção)"),
    'predio_corte': ("predio_corte((0,0,0), andares=3)", "predio_corte(loc, andares=8, pe=0.9) -> (raiz, pilares, altura)", "esqueleto de prédio com lajes e pilares; pinte os pilares com trocar_cor (construção, estrutura, peso)"),
    'escudo': ("escudo((0,0,0.8), esc=1.0)", "escudo(loc, esc=1.0, cor='destaque') -> raiz", "escudo de futebol genérico, sem clube real (times, licença, marca)"),
    'mesa_pingue': ("mesa_pingue((0,0,0))", "mesa_pingue(loc, esc=1.0) -> (raiz, rede)", "mesa de tênis de mesa (2,74 m, comprimento em x) com linhas e rede (tênis de mesa, esporte olímpico)"),
    'raquete': ("raquete((0,0,0), esc=3.0)", "raquete(loc, esc=1.0) -> (raiz, lamina)", "raquete de tênis de mesa em pé, de frente para -y, borracha alerta (tênis de mesa, giro, efeito)"),
    'ator_mocap': ("ator_mocap((0,0,0))", "ator_mocap(loc, esc=1.0) -> (raiz, corpo, marcadores)", "ator de captura de movimentos em pose T, macacão escuro com bolinhas (marcadores); sumir(corpo) deixa só as bolinhas (mocap, games, cinema, animação)"),
    'esqueleto': ("esqueleto((0,0,0))", "esqueleto(loc, esc=1.0) -> (raiz, ossos, juntas)", "esqueleto digital em pose T, ossos creme e juntas laranja, mesmas posições do ator_mocap (mocap, animação, corpo)"),
    'monstro': ("monstro((0,0,0))", "monstro(loc, esc=1.0) -> raiz", "criatura genérica em pose T com chifres e garras, mesmo esqueleto do ator_mocap (vilão, personagem de game, fantasia)"),
    'camera_mocap': ("camera_mocap((0,0,1),(0,-3,0))", "camera_mocap(loc, mira, esc=1.0) -> (raiz, anel)", "câmera infravermelha apontada para `mira`, anel de LEDs animável (mocap, rastreamento, visão computacional); pontos prontos em trelica_mocap(n=12)"),
    'trofeu': ("trofeu((0,0,0), esc=1.0)", "trofeu(loc, esc=1.0, cor='destaque') -> (raiz, taca)", "troféu genérico de duas alças, sem imitar estatueta real (prêmios, Jogo do Ano, campeão)"),
    'lua': ("lua((0,0,1.0), r=0.9)", "lua(loc, r=1.0) -> (raiz, corpo)", "Lua com mares e crateras; cores(corpo, [(t, 'creme')]) deixa mais brilhante (superlua, eclipse, marés, astronomia)"),
    'orbita': ("orbita((0,0,1.2), a=1.1, b=0.9, n=28)", "orbita(centro, a=4.0, b=3.2, n=40) -> (raiz, pontos)", "órbita oval tracejada no plano x-z (de frente); Terra no foco (z + sqrt(a²-b²)); ponto_orbita(centro, a, b, ang) e percorrer(o, centro, a, b, t0, t1, ang0, ang1) levam a peça pela órbita (ang 0 = mais perto)"),
    'poltrona': ("poltrona((0,0,0))", "poltrona(loc)", "poltrona de cinema virada para o fundo (+y) (cinema, teatro, plateia)"),
    'balde_pipoca': ("balde_pipoca((0,0,0))", "balde_pipoca(loc, esc=1.0) -> (raiz, pipocas)", "balde de pipoca listrado creme e laranja (cinema, comida, preço)"),
    'ingresso': ("ingresso((0,0,0), larg=2.4, alt=1.1)", "ingresso(loc, partes=((fração, cor), ...), larg=4.0, alt=1.8) -> (raiz, fatias)", "ingresso em pé já cortado em fatias proporcionais; mova as fatias (divisão de dinheiro, bilheteria, show)"),
    'musaranho': ("musaranho((0,0,0))", "musaranho(loc, esc=1.0, cor='destaque_escuro', rot_z=0) -> (raiz, pelo)", "musaranho de perfil, focinho para +x; `pelo` = lista de partes para cores() (animais, espécie nova, roedores e afins)"),
    'cranio': ("cranio((0,0,0))", "cranio(loc, esc=1.0, rot_z=0) -> (raiz, dentes)", "crânio de bicho pequeno de perfil, focinho para +x; anime a cor dos dentes com cores() (biologia, fósseis, espécies)"),
    'microscopio': ("microscopio((0,0,0))", "microscopio(loc, esc=1.0) -> raiz", "microscópio de bancada (laboratório, ciência, saúde)"),
    'armadilha': ("armadilha((0,0,0))", "armadilha(loc, esc=1.0) -> (raiz, porta)", "caixa de captura viva, boca para -x; porta.rotation_euler y: radianos(-85) aberta, 0 fechada (pesquisa de campo, animais)"),
    'arvore_parentesco': ("arvore_parentesco((0,0,0))", "arvore_parentesco(loc, esc=1.0) -> (raiz, novo, ponta)", "árvore de parentesco com um galho novo laranja; surgir(novo, t) (evolução, DNA, espécies, famílias)"),
    'chama': ("chama((0,0,0), 1.6)", "chama(loc, esc=1.0) -> raiz", "labareda low-poly com pivô na base; tremer(raiz, t0, t1) faz tremular (fogo, incêndio, calor, queimada)"),
    'bombeiro': ("bombeiro((0,0,0), 1.5)", "bombeiro(loc, esc=1.0, rot_z=0)", "bombeiro genérico com capacete e faixas (incêndio, resgate, emergência)"),
    'escombros': ("escombros((0,0,0))", "escombros(loc, esc=1.0) -> (raiz, brasas, tampa)", "monte de escombros aberto na frente com brasas no miolo; cores(brasa, ...) apaga/acende, mova a tampa para abrir o vão (incêndio, demolição, obra)"),
    'aliancas': ("aliancas((0,0,1.0))", "aliancas(loc, esc=1.0) -> (raiz, pedra)", "par de alianças entrelaçadas em pé, de frente para -y; pedrinha creme no alto (casamento, união, parceria, acordo)"),
    'ventilador': ("ventilador((0,0,0))", "ventilador(loc, esc=1.0, rot_z=0) -> (raiz, rotor, motor)", "ventilador de pé, de frente para -y; girar(rotor, t0, t1, voltas) gira as pás, motor muda de cor (calor, verão, casa, energia)"),
}
CENARIOS = {
    'base_lancamento': ("cenario_base_lancamento()", "cenario_base_lancamento()",
              "ABERTO: base de lançamento no litoral: plataforma de concreto em placas com faixas laranja (|x| = 7,5), tanques e galpões nas laterais, mesa de lançamento em anel ao fundo-esquerda (x -14), praia e mar até o horizonte; miolo (|x| < 7, y -12 a 6) livre",
              "foguetes, lançamentos, SpaceX, Starship, espaço visto do chão"),
    'porto': ("cenario_porto()", "cenario_porto()",
              "ABERTO: porto de contêineres: cais de concreto em placas com faixa laranja na borda (y = 5), pilhas de contêineres nas laterais, postes altos, mar até a outra margem com morros, cidade e chaminés; miolo do cais (|x| < 8, y -16 a 5) livre",
              "comércio exterior, tarifas, importação, exportação, frete, navios, China"),
    'plenario': ("cenario_plenario()", "cenario_plenario()",
              "plenário (Câmara/Senado): carpete em placas, bancadas em arco nas laterais, mesa diretora elevada no fundo, painel de votação com luzes e brasão; corredor central livre para maquete",
              "política, Congresso, leis, votações, orçamento, emendas, eleições"),
    'montanha': ("cenario_montanha()", "cenario_montanha(livre=(x0, x1, y0, y1))",
                 "ABERTO: clareira de montanha de dia, com capim e pedrinhas, mata de pinheiros e picos nevados no horizonte; `livre` fica sem árvores",
                 "montanha, animais, natureza, trilha, neve, expedição, espécies"),
    'cinema': ("cenario_cinema()", "cenario_cinema() -> (tela, lugares)",
              "sala de cinema: tela grande no fundo, cortinas, poltronas em dois blocos, vigas e luminárias; corredor central livre; `lugares` = posições dos assentos",
              "cinema, filmes, bilheteria, estreias, plateia, teatro"),
    'rodovia': ("cenario_rodovia()", "cenario_rodovia(comp=300)",
              "ABERTO: rodovia de 3 faixas indo até o horizonte (x = -3.5, 0, 3.5; ao longo de +y), acostamento, defensas, postes altos e pórticos de sinalização, pasto com árvores e morros",
              "estrada, trânsito, feriado, viagem, engarrafamento, caminhões, pedágio"),
    'cidade': ("cenario_cidade()", "cenario_cidade()",
              "ABERTO: calçada em placas, torres altas com janelas ao fundo e mar no horizonte; centro livre",
              "construção, prédios, imóveis, trânsito, vida na cidade"),
    'floresta': ("cenario_floresta()", "cenario_floresta(livre=(x0, x1, y0, y1))",
              "ABERTO: mata fechada até o horizonte, morros cobertos de mata e nuvens escuras de tempestade; o retângulo `livre` fica sem árvores para as peças da cena (use arvore_solta ali)",
              "floresta, parques nacionais, tornado, tempestade, queimada, desmatamento, Amazônia"),
    'escritorio': ("cenario_escritorio()", "cenario_escritorio()",
              "escritório vazio: carpete em placas, janelas de dia e relógio no fundo, quadro de avisos, baias com monitores desligados nas laterais, bebedouro; centro livre",
              "trabalho, feriado, CLT, empresas, salário, rotina de escritório"),
    'quarto': ("cenario_quarto()", "cenario_quarto()",
              "quarto escuro: piso de tábuas, janela de noite com lua, cama, escrivaninha com luminária, quadro; centro livre",
              "cotidiano, rotina, sono, tempo, comportamento, vida em casa"),
    'estudio_mocap': ("cenario_estudio_mocap()", "cenario_estudio_mocap()",
              "estúdio de captura de movimentos: sala escura com painéis acústicos, piso em placas com a área de captura marcada com fita, treliça no alto em volta da área (câmeras em trelica_mocap()), mesa com monitores; centro livre",
              "captura de movimentos, games, cinema, efeitos especiais, animação"),
    'ginasio': ("cenario_ginasio()", "cenario_ginasio()",
              "ginásio coberto: piso em placas, área de jogo cercada por barreiras baixas, arquibancada com torcida no fundo, placar e refletores; centro livre",
              "tênis de mesa, vôlei, basquete, esportes de quadra, campeonatos indoor"),
    'estadio': ("cenario_estadio()", "cenario_estadio()",
              "estádio: gramado em faixas, linhas, arquibancadas com torcida nos 3 lados, cobertura com luzes; centro livre",
              "futebol, esportes, grandes eventos, multidões"),
    'supermercado': ("cenario_supermercado()", "cenario_supermercado()",
              "supermercado: piso de placas, freezers verticais de vidro no fundo, gôndolas laterais, placas de corredor, luminárias; centro livre",
              "comida, preços, consumo, cadeia de frio, varejo"),
    'banco': ("cenario_banco(cofre_x=2.6, caixa_x=-2.6)", "cenario_banco(cofre_x, caixa_x)",
              "agência bancária: piso de mármore, porta de cofre redonda, balcão de caixa, colunas, plantas, fila",
              "dinheiro, cripto, golpes, Pix, juros"),
    'laboratorio': ("cenario_laboratorio()", "cenario_laboratorio()",
              "laboratório: piso de placas, bancadas com monitores e vidrarias, quadro, estantes, luminárias; centro livre para maquete",
              "ciência, clima, espaço, saúde, experimentos"),
    'quarto_gamer': ("cenario_quarto_gamer()", "cenario_quarto_gamer()",
              "quarto gamer: piso de tábuas, TV grande sobre rack com console (LED laranja), sofá, estante de jogos, tapete, pôsteres; centro livre",
              "videogames, consoles, lançamentos de jogos, streaming, tecnologia em casa"),
    'datacenter': ("cenario_datacenter()", "cenario_datacenter()",
              "sala de servidores: piso elevado, fileiras de racks no fundo e nas laterais, calhas de cabos, luminárias, porta de vidro; centro livre",
              "nuvem, internet, panes, IA, big techs, dados"),
    'mar': ("cenario_mar()", "cenario_mar(nivel=0.0)",
              "ABERTO: mar low-poly até o horizonte, ilhas ao longe; nivel = altura da água",
              "oceano, El Niño, correntes, navios, praia"),
    'campo': ("cenario_campo()", "cenario_campo()",
              "ABERTO: campo low-poly até o horizonte, morros ao longe, poucas árvores nas bordas; miolo plano e livre",
              "rede elétrica, linhas de transmissão, energia, apagão"),
    'espaco': ("cenario_espaco()", "cenario_espaco()",
              "ABERTO: espaço sideral escuro com estrelas e uma lua ao longe; sem chão",
              "satélites, foguetes, planetas, astronomia"),
}
ELEMENTOS = [
    ("rotulo(t, fim, texto)", "texto amarelo com borda preta no topo (o 1º é o gancho_rotulo)"),
    ("chip(t, fim, '● Texto', cor)", "selo de status branco com bolinha (vermelho, verde, amarelo, azul)"),
    ("foco(loc, t0, t1)", "losango amarelo flutuando sobre o objeto em destaque"),
    ("contador(rotulo, marcas)", "contador no canto para vídeos em lista (PASSO 2/5)"),
    ("terminal(t, fim, texto)", "janela de terminal com digitação (temas de tecnologia)"),
]


def miniaturas():
    """Renderiza uma miniatura PNG de cada peça e cenário (Blender, motor Workbench)."""
    import bpy                                   # bpy = API do Blender em Python (só existe com Blender/bpy instalado)
    from hype3d import nova_cena, cenario_banco, chao, vazio
    import hype3d as H
    pasta = os.path.join(raiz, 'assets', 'vitrine'); os.makedirs(pasta, exist_ok=True)
    # lista de (nome, código, é_cenário?) juntando peças e cenários (list comprehension + concatenação)
    itens = [(n, v[0], False) for n, v in PECAS.items()] + [(n, v[0], True) for n, v in CENARIOS.items()]
    for nome, chamada, eh_cenario in itens:      # desconstrói cada tupla em 3 variáveis
        s = nova_cena(400, 400 if not eh_cenario else 600)   # cena vazia (quadrada para peça, vertical para cenário)
        s.world.color = H.COR['fundo']
        exec(chamada, vars(H))                   # exec = executa o TEXTO como código Python (aqui, a chamada que desenha a peça)
                                                 # vars(H) = usa as funções do hype3d como "escopo" desse código
        # enquadramento automático: acha a caixa que envolve todos os vértices e aponta a câmera para o centro
        objs = [o for o in s.objects if o.type in ('MESH', 'FONT', 'CURVE')]
        bpy.context.view_layer.update()
        pts = [o.matrix_world @ v.co for o in objs if o.type == 'MESH' for v in o.data.vertices]
        if not pts:
            pts = [o.matrix_world.translation for o in objs]
        mn = [min(p[i] for p in pts) for i in range(3)]; mx = [max(p[i] for p in pts) for i in range(3)]   # mínimos/máximos em x, y, z
        c = [(a + b) / 2 for a, b in zip(mn, mx)]; tam = max(b - a for a, b in zip(mn, mx))
        alvo = vazio(c, 'alvo')
        if eh_cenario:
            pos = (0, -9.5, 5.0); c = (0, 1, 1.2); alvo.location = c
        else:
            d = tam * 2.1 + 1.0
            pos = (c[0] + d * 0.55, c[1] - d * 0.75, c[2] + d * 0.45)
        bpy.ops.object.camera_add(location=pos)
        cam = bpy.context.object; cam.data.lens = 50 if not eh_cenario else 20
        k = cam.constraints.new('TRACK_TO'); k.target = alvo; k.track_axis = 'TRACK_NEGATIVE_Z'; k.up_axis = 'UP_Y'   # câmera sempre olhando para o alvo
        s.camera = cam
        s.render.filepath = os.path.join(pasta, nome + '.png')
        bpy.ops.render.render(write_still=True)
        print('ok', nome)


def catalogo():
    """Escreve assets/catalogo.md (Markdown) com tabelas de cenários, peças, elementos, sons e músicas."""
    # L = lista de linhas do arquivo; no fim junta tudo com "\n" (como um StringBuilder + string.Join)
    L = ["# Catálogo do acervo — O Miolo", "",
         "Leia este arquivo em vez do código. Para usar: chame a função em `cena.py` (`from hype3d import *`).",
         "Item novo: crie em `lib/hype3d.py` (estilo low-poly, cores de `COR`, quinas arredondadas), registre em `lib/catalogo.py` e rode `python3 lib/catalogo.py`.", "",
         "## Paleta (`lib/paleta.py`, use só estes nomes)", "",
         " · ".join(f"`{k}` {v}" for k, v in __import__('paleta').HEX.items()), "",   # f"..{x}.." = string interpolada ($"..{x}..")
         "Tons escuros e sólidos; o laranja (`destaque`) é o único destaque da cena.", "",
         "## Cenários (fechados por padrão; ABERTO só quando o tema é o próprio ambiente)", "", "| Nome | Chamada | O que tem | Serve para | Miniatura |", "|---|---|---|---|---|"]
    for n, (_, ass, desc, uso) in CENARIOS.items():
        L.append(f"| {n} | `{ass}` | {desc} | {uso} | ![](vitrine/{n}.png) |")
    L += ["", "## Peças", "", "| Nome | Chamada | Uso | Miniatura |", "|---|---|---|---|"]
    for n, (_, ass, desc) in PECAS.items():
        L.append(f"| {n} | `{ass}` | {desc} | ![](vitrine/{n}.png) |")
    L += ["", "## Elementos de explicação", "", "| Chamada | O que faz |", "|---|---|"]
    L += [f"| `{a}` | {d} |" for a, d in ELEMENTOS]
    L += ["", "## Animações", "", "`surgir(o, t)` · `sumir(o, t)` · `subir_do_chao(o, t)` · `mover(o, t0, t1, ate)` · `voar(o, t0, dur, ate)` · "
          "`piscar(o, t)` · `trocar_cor(o, t, cor)` · `cores(o, [(t, cor), ...])` · `crescer_cabo(o, t0, t1)` · `fluir(lista, t0, t1)` · `estourar(raiz, t)` · `girar(o, t0, t1, voltas, eixo)` · `tombar(arv, t, direcao)` · `camera([(t, pos, alvo[, lente])])`", "",
          "## Sons (`assets/sons/`, chame `som(t, nome)`; as animações já tocam o seu)", "", "| Nome | Quando usar |", "|---|---|"]
    L += [f"| {n} | {d} |" for n, d in S.DESCRICAO.items()]
    L += ["", "## Músicas (`assets/musica/<clima>/`, escolhida pelo `clima` do roteiro)", ""]
    pm = os.path.join(raiz, 'assets', 'musica')
    for clima in sorted(os.listdir(pm)):
        faixas = ", ".join(sorted(os.listdir(os.path.join(pm, clima))))
        L.append(f"- **{clima}**: {faixas}")
    L += ["", "## Fontes", "", "- Lilita One (OFL) — legenda, rótulos e selos. Licença em `assets/LICENCAS/`."]
    open(os.path.join(raiz, 'assets', 'catalogo.md'), 'w', encoding='utf-8').write("\n".join(L) + "\n")   # File.WriteAllText
    print('catálogo ok')


def vitrine():
    """junta as miniaturas numa imagem só (assets/vitrine/vitrine.png)"""
    from PIL import Image, ImageDraw, ImageFont   # Pillow: biblioteca de imagens (como System.Drawing)
    d = os.path.join(raiz, 'assets', 'vitrine'); fnt = os.path.join(raiz, 'assets', 'fontes', 'LilitaOne-Regular.ttf')
    nomes = sorted(x[:-4] for x in os.listdir(d) if x.endswith('.png') and x != 'vitrine.png')
    cols, w, h = 5, 260, 300; rows = (len(nomes) + cols - 1) // cols   # `//` = divisão inteira (arredonda para baixo)
    img = Image.new('RGB', (cols * w, rows * h + 90), (28, 40, 48)); dr = ImageDraw.Draw(img)
    dr.text((20, 20), 'Acervo O Miolo', font=ImageFont.truetype(fnt, 48), fill=(255, 214, 10))
    f28 = ImageFont.truetype(fnt, 28)
    for i, n in enumerate(nomes):
        im = Image.open(os.path.join(d, n + '.png')).convert('RGB'); im.thumbnail((240, 240))
        x = (i % cols) * w + 10; y = 90 + (i // cols) * h
        img.paste(im, (x + (240 - im.width) // 2, y))
        dr.text((x + 120, y + 255), n, font=f28, fill=(255, 214, 10), anchor='mm', stroke_width=3, stroke_fill=(0, 0, 0))
    img.save(os.path.join(d, 'vitrine.png'))


if __name__ == '__main__':                      # "Main"
    if '--so-texto' not in sys.argv:             # `not in` = !lista.Contains(...)
        miniaturas()
        vitrine()
    catalogo()

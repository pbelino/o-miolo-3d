# Catálogo do acervo — O Miolo

Leia este arquivo em vez do código. Para usar: chame a função em `cena.py` (`from hype3d import *`).
Item novo: crie em `lib/hype3d.py` (estilo low-poly, cores de `COR`, quinas arredondadas), registre em `lib/catalogo.py` e rode `python3 lib/catalogo.py`.

## Paleta (`lib/paleta.py`, use só estes nomes)

`fundo` #2D343A · `grafite` #1E2328 · `cinza` #4A535B · `cinza_claro` #8A939B · `creme` #E8E2D6 · `destaque` #FFA103 · `destaque_escuro` #C46A00 · `frio` #5B7A8C · `alerta` #E0482A · `pele` #C9B4A0 · `verde` #46524B · `verde2` #55625A

Tons escuros e sólidos; o laranja (`destaque`) é o único destaque da cena.

## Cenários (fechados por padrão; ABERTO só quando o tema é o próprio ambiente)

| Nome | Chamada | O que tem | Serve para | Miniatura |
|---|---|---|---|---|
| base_lancamento | `cenario_base_lancamento()` | ABERTO: base de lançamento no litoral: plataforma de concreto em placas com faixas laranja (|x| = 7,5), tanques e galpões nas laterais, mesa de lançamento em anel ao fundo-esquerda (x -14), praia e mar até o horizonte; miolo (|x| < 7, y -12 a 6) livre | foguetes, lançamentos, SpaceX, Starship, espaço visto do chão | ![](vitrine/base_lancamento.png) |
| porto | `cenario_porto()` | ABERTO: porto de contêineres: cais de concreto em placas com faixa laranja na borda (y = 5), pilhas de contêineres nas laterais, postes altos, mar até a outra margem com morros, cidade e chaminés; miolo do cais (|x| < 8, y -16 a 5) livre | comércio exterior, tarifas, importação, exportação, frete, navios, China | ![](vitrine/porto.png) |
| plenario | `cenario_plenario()` | plenário (Câmara/Senado): carpete em placas, bancadas em arco nas laterais, mesa diretora elevada no fundo, painel de votação com luzes e brasão; corredor central livre para maquete | política, Congresso, leis, votações, orçamento, emendas, eleições | ![](vitrine/plenario.png) |
| montanha | `cenario_montanha(livre=(x0, x1, y0, y1))` | ABERTO: clareira de montanha de dia, com capim e pedrinhas, mata de pinheiros e picos nevados no horizonte; `livre` fica sem árvores | montanha, animais, natureza, trilha, neve, expedição, espécies | ![](vitrine/montanha.png) |
| cinema | `cenario_cinema() -> (tela, lugares)` | sala de cinema: tela grande no fundo, cortinas, poltronas em dois blocos, vigas e luminárias; corredor central livre; `lugares` = posições dos assentos | cinema, filmes, bilheteria, estreias, plateia, teatro | ![](vitrine/cinema.png) |
| rodovia | `cenario_rodovia(comp=300)` | ABERTO: rodovia de 3 faixas indo até o horizonte (x = -3.5, 0, 3.5; ao longo de +y), acostamento, defensas, postes altos e pórticos de sinalização, pasto com árvores e morros | estrada, trânsito, feriado, viagem, engarrafamento, caminhões, pedágio | ![](vitrine/rodovia.png) |
| cidade | `cenario_cidade()` | ABERTO: calçada em placas, torres altas com janelas ao fundo e mar no horizonte; centro livre | construção, prédios, imóveis, trânsito, vida na cidade | ![](vitrine/cidade.png) |
| floresta | `cenario_floresta(livre=(x0, x1, y0, y1))` | ABERTO: mata fechada até o horizonte, morros cobertos de mata e nuvens escuras de tempestade; o retângulo `livre` fica sem árvores para as peças da cena (use arvore_solta ali) | floresta, parques nacionais, tornado, tempestade, queimada, desmatamento, Amazônia | ![](vitrine/floresta.png) |
| escritorio | `cenario_escritorio()` | escritório vazio: carpete em placas, janelas de dia e relógio no fundo, quadro de avisos, baias com monitores desligados nas laterais, bebedouro; centro livre | trabalho, feriado, CLT, empresas, salário, rotina de escritório | ![](vitrine/escritorio.png) |
| quarto | `cenario_quarto()` | quarto escuro: piso de tábuas, janela de noite com lua, cama, escrivaninha com luminária, quadro; centro livre | cotidiano, rotina, sono, tempo, comportamento, vida em casa | ![](vitrine/quarto.png) |
| estudio_mocap | `cenario_estudio_mocap()` | estúdio de captura de movimentos: sala escura com painéis acústicos, piso em placas com a área de captura marcada com fita, treliça no alto em volta da área (câmeras em trelica_mocap()), mesa com monitores; centro livre | captura de movimentos, games, cinema, efeitos especiais, animação | ![](vitrine/estudio_mocap.png) |
| ginasio | `cenario_ginasio()` | ginásio coberto: piso em placas, área de jogo cercada por barreiras baixas, arquibancada com torcida no fundo, placar e refletores; centro livre | tênis de mesa, vôlei, basquete, esportes de quadra, campeonatos indoor | ![](vitrine/ginasio.png) |
| estadio | `cenario_estadio()` | estádio: gramado em faixas, linhas, arquibancadas com torcida nos 3 lados, cobertura com luzes; centro livre | futebol, esportes, grandes eventos, multidões | ![](vitrine/estadio.png) |
| supermercado | `cenario_supermercado()` | supermercado: piso de placas, freezers verticais de vidro no fundo, gôndolas laterais, placas de corredor, luminárias; centro livre | comida, preços, consumo, cadeia de frio, varejo | ![](vitrine/supermercado.png) |
| banco | `cenario_banco(cofre_x, caixa_x)` | agência bancária: piso de mármore, porta de cofre redonda, balcão de caixa, colunas, plantas, fila | dinheiro, cripto, golpes, Pix, juros | ![](vitrine/banco.png) |
| laboratorio | `cenario_laboratorio()` | laboratório: piso de placas, bancadas com monitores e vidrarias, quadro, estantes, luminárias; centro livre para maquete | ciência, clima, espaço, saúde, experimentos | ![](vitrine/laboratorio.png) |
| quarto_gamer | `cenario_quarto_gamer()` | quarto gamer: piso de tábuas, TV grande sobre rack com console (LED laranja), sofá, estante de jogos, tapete, pôsteres; centro livre | videogames, consoles, lançamentos de jogos, streaming, tecnologia em casa | ![](vitrine/quarto_gamer.png) |
| datacenter | `cenario_datacenter()` | sala de servidores: piso elevado, fileiras de racks no fundo e nas laterais, calhas de cabos, luminárias, porta de vidro; centro livre | nuvem, internet, panes, IA, big techs, dados | ![](vitrine/datacenter.png) |
| mar | `cenario_mar(nivel=0.0)` | ABERTO: mar low-poly até o horizonte, ilhas ao longe; nivel = altura da água | oceano, El Niño, correntes, navios, praia | ![](vitrine/mar.png) |
| campo | `cenario_campo()` | ABERTO: campo low-poly até o horizonte, morros ao longe, poucas árvores nas bordas; miolo plano e livre | rede elétrica, linhas de transmissão, energia, apagão | ![](vitrine/campo.png) |
| espaco | `cenario_espaco()` | ABERTO: espaço sideral escuro com estrelas e uma lua ao longe; sem chão | satélites, foguetes, planetas, astronomia | ![](vitrine/espaco.png) |

## Peças

| Nome | Chamada | Uso | Miniatura |
|---|---|---|---|
| drone_show | `drone_show(loc, esc=1.0) -> (raiz, luz)` | drone de show de luzes (quadricóptero) com LED laranja embaixo; cores(luz, ...) troca a cor do LED (drones, réveillon, show de luzes, formação) | ![](vitrine/drone_show.png) |
| foguete_starship | `foguete_starship(loc, esc=1.0) -> (raiz, chama, pinos)` | propulsor reutilizável em pé (~10 m, pivô na base), sem pernas, aletas em grade e 2 pinos laranja nas laterais ±y (z ~ 9,45); chama nasce em escala 0 (Starship, SpaceX, foguetes, pouso) | ![](vitrine/foguete_starship.png) |
| torre_captura | `torre_captura(loc, esc=1.0, alt=14.0, z_bracos=9.6) -> (raiz, braco_a, braco_b)` | torre de lançamento em treliça com 2 braços (hashis) para +x; braços abertos ±35° em z, fechados 0 seguram o foguete em x ~ 3,1 (Starship, captura, lançamento) | ![](vitrine/torre_captura.png) |
| petroleiro | `petroleiro(loc, esc=1.0) -> raiz` | petroleiro (~30 m, comprimento em x, proa em +x), convés com tanques e ponte creme na popa; fundo do casco visível de baixo d'água (petróleo, Ormuz, frete) | ![](vitrine/petroleiro.png) |
| mina_naval | `mina_naval(loc, esc=1.0) -> (raiz, sensor)` | mina de fundo de influência (sem chifres) com anel de sensores laranja; anime o sensor quando ela sente o navio (minas, Ormuz, guerra explicada) | ![](vitrine/mina_naval.png) |
| aviao | `aviao(loc, esc=1.0, aberto=False, fileiras=10) -> (raiz, poltronas)` | avião de passageiros (~12 m, nariz em +x); aberto=True mostra a cabine com fileiras de 4 poltronas para colorir por lote/preço (passagem, voo, aviação) | ![](vitrine/aviao.png) |
| submarino | `submarino(loc, esc=1.0) -> (raiz, helice, reator)` | submarino (~16 m, proa em +x) com vela, lemes em cruz, hélice (girar eixo=0) e escotilha laranja do reator (submarino nuclear, marinha, fundo do mar) | ![](vitrine/submarino.png) |
| conteiner | `conteiner(loc, cor='cinza', esc=1.0, rot_z=0) -> (raiz, corpo)` | contêiner de navio (6 m, comprimento em x) com nervuras e portas em +x; anime a cor do corpo (porto, importação, frete, comércio exterior) | ![](vitrine/conteiner.png) |
| navio | `navio(loc, esc=1.0) -> raiz` | navio porta-contêiner (~34 m, comprimento em x, proa em +x) com contêineres no convés; mova a raiz para atracar/zarpar (porto, exportação, frete) | ![](vitrine/navio.png) |
| guindaste | `guindaste(loc, esc=1.0) -> (raiz, gancho)` | guindaste de cais com lança sobre a água (+y); mova o gancho (filho da raiz) e prenda um contêiner nele (porto, carga e descarga) | ![](vitrine/guindaste.png) |
| brinquedo | `brinquedo(loc, esc=1.0, cor='destaque') -> (raiz, corpo)` | robozinho de brinquedo de frente para -y (produto importado, preço, consumo, Natal) | ![](vitrine/brinquedo.png) |
| freezer | `freezer(loc, esc=1.0) -> (raiz, vidro, produtos)` | freezer horizontal com tampa de vidro e produtos; cores no vidro = temperatura | ![](vitrine/freezer.png) |
| central | `central(loc) -> (raiz, tela)` | armário de controle com tela e LEDs (sistema industrial, automação) | ![](vitrine/central.png) |
| termometro | `termometro(loc, esc=1.0) -> (raiz, base)` | termômetro de pé; anime base.scale z (0.25 frio → 1 quente) | ![](vitrine/termometro.png) |
| pessoa | `pessoa(loc, cor_corpo='amarelo', esc=1.0)` | personagem genérico (cliente, funcionário) | ![](vitrine/pessoa.png) |
| hacker | `hacker(loc)` | personagem de capuz escuro (invasor, golpista) | ![](vitrine/hacker.png) |
| carteira | `carteira(loc, cor)` | carteira de dinheiro/cripto; filho [0] é o corpo (use em piscar) | ![](vitrine/carteira.png) |
| antena | `antena(loc) -> (raiz, ondas)` | torre com ondas de sinal (internet, conexão) | ![](vitrine/antena.png) |
| cofre | `cofre(loc, esc=1.0) -> (raiz, porta)` | cofre com porta animável (girar porta.rotation_euler z) | ![](vitrine/cofre.png) |
| cadeado | `cadeado(loc, esc=1.0)` | segurança, bloqueio | ![](vitrine/cadeado.png) |
| chave | `chave(loc)` | aprovação, acesso | ![](vitrine/chave.png) |
| moeda | `moeda(loc, deitada=False)` | uma moeda dourada | ![](vitrine/moeda.png) |
| pilha_moedas | `pilha_moedas(loc, n) -> lista` | pilha de moedas (dinheiro guardado) | ![](vitrine/pilha_moedas.png) |
| pedestal | `pedestal(loc, cor, r=2.2)` | base redonda para destacar um conceito | ![](vitrine/pedestal.png) |
| arvore | `arvore(loc, esc, tipo='pinho' ou 'copa')` | vegetação (cenários externos) | ![](vitrine/arvore.png) |
| pedra | `pedra(loc, esc)` | detalhe de cenário | ![](vitrine/pedra.png) |
| torre_linha | `torre_linha(loc, esc=1.0)` | torre de transmissão; pontos de cabo em (x ± 0.75*esc, y, 2.75*esc) (energia, apagão, linhas) | ![](vitrine/torre_linha.png) |
| subestacao | `subestacao(loc, esc=1.0) -> (raiz, disjuntor)` | subestação compacta: cerca, 2 transformadores, pórtico e disjuntor; disjuntor laranja = desarmou (corte de carga) | ![](vitrine/subestacao.png) |
| casa | `casa(loc, esc=1.0) -> (raiz, janela)` | casinha de bairro com janela que acende/apaga (consumo, bairros, cidade) | ![](vitrine/casa.png) |
| usina | `usina(loc, esc=1.0) -> (raiz, luz)` | usina geradora genérica sem fumaça; luz de status (frio = gerando, alerta = falha) | ![](vitrine/usina.png) |
| placa | `placa(texto, loc, tam=0.32)` | plaqueta com texto presa num objeto; loc z é o CENTRO. Solta no chão, sobe sozinha para não afundar no piso; prefira pôr acima do objeto (ex.: z = altura do objeto + 0.3) | ![](vitrine/placa.png) |
| seta | `seta(loc, comp=1.6, rot_z=0, cor='cinza_claro')` | seta deitada: vento, corrente, direção (rot_z em graus) | ![](vitrine/seta.png) |
| nuvem | `nuvem(loc, esc=1.0, cor='cinza_claro')` | nuvem low-poly (chuva, clima) | ![](vitrine/nuvem.png) |
| gotas | `gotas(loc, n=6) -> lista` | gotas de chuva para cair de uma nuvem | ![](vitrine/gotas.png) |
| globo | `globo(loc, r=1.5)` | planeta com oceano e continentes (girar rotation_euler z) | ![](vitrine/globo.png) |
| satelite | `satelite(loc, esc=1.0)` | satélite/telescópio com painéis; filho [0] é o corpo | ![](vitrine/satelite.png) |
| celular | `celular(loc, esc=1.0) -> (raiz, tela)` | smartphone em pé de frente para a câmera; anime a tela (sinal, mensagem, app) | ![](vitrine/celular.png) |
| servidor | `servidor(loc, esc=1.0) -> (raiz, luz)` | rack de servidor (nuvem, datacenter); anime a luz: frio = ok, destaque = carga, alerta = falha | ![](vitrine/servidor.png) |
| satelite_dtc | `satelite_dtc(loc, esc=1.0) -> (raiz, antena)` | satélite de celular direto (Starlink): antena plana grande embaixo + painéis; antena é o destaque | ![](vitrine/satelite_dtc.png) |
| sonda | `sonda(loc, esc=1.0) -> (raiz, prato)` | sonda de espaço profundo (Voyager): prato grande apontando para -y, hastes; prato é o destaque | ![](vitrine/sonda.png) |
| parabolica | `parabolica(loc, esc=1.0, inclina=50) -> (raiz, prato)` | antena parabólica gigante de solo (rastreio de sondas, rádio-telescópio); prato inclinado para o céu | ![](vitrine/parabolica.png) |
| camera_estadio | `camera_estadio(loc, esc=1.0) -> (raiz, lente)` | câmera de rastreamento pendurada por uma haste; lente laranja apontando para -y (estádio, vigilância, medição) | ![](vitrine/camera_estadio.png) |
| bola_sensor | `bola_sensor(loc, r=1.0) -> (raiz, nucleo)` | bola de gomos separados com sensor laranja visível no centro (futebol, tecnologia no esporte) | ![](vitrine/bola_sensor.png) |
| processador | `processador(loc, esc=1.0) -> (raiz, nucleo)` | chip de IA deitado (GPU): placa com pinos, núcleo laranja e memórias; anime o núcleo (cores/piscar) | ![](vitrine/processador.png) |
| galaxia | `galaxia(loc, r=6.0, inclina=60) -> (raiz, nucleo)` | galáxia espiral: núcleo creme e dois braços de pontinhos (astronomia, distâncias, supernovas) | ![](vitrine/galaxia.png) |
| estrela_dupla | `estrela_dupla(loc, esc=1.0) -> (raiz, ana, vizinha, fluxo)` | anã branca com disco + estrela vizinha grande e trilha de gás entre elas; fluir(fluxo, t0, t1) faz o gás correr | ![](vitrine/estrela_dupla.png) |
| explosao | `explosao(loc, r=2.4) -> (raiz, nucleo, cacos)` | supernova/estouro: bola laranja com cacos; nasce invisível, use estourar(raiz, t) | ![](vitrine/explosao.png) |
| missil | `missil(loc, esc=1.0) -> (raiz, ponta)` | míssil de cruzeiro deitado apontando para +x, ponta laranja (defesa, guerra explicada, radar) | ![](vitrine/missil.png) |
| quasar | `quasar(loc, esc=1.0) -> (raiz, disco)` | buraco negro com disco de gás laranja e dois jatos (quasar, buracos negros, astronomia) | ![](vitrine/quasar.png) |
| carro | `carro(loc, esc=1.0, cor='cinza') -> (raiz, freio)` | carro de passeio, frente para +y, luz de freio na traseira (-y); cores(freio, ...) acende/apaga (trânsito, estrada, engarrafamento) | ![](vitrine/carro.png) |
| caminhao | `caminhao(loc, esc=1.0, rot_z=0) -> (raiz, bau)` | caminhão baú, frente para +x (frete, diesel, entrega, logística) | ![](vitrine/caminhao.png) |
| corte_gramado | `corte_gramado(loc, esc=1.0) -> (raiz, camadas)` | corte do gramado sintético: cascalho com drenos, manta, areia, cortiça e fios verdes; camadas em dict | ![](vitrine/corte_gramado.png) |
| calendario | `calendario(loc, esc=1.0, ano='2026') -> (raiz, folhas)` | calendário de pé num cavalete com 12 folhas (JAN na frente, DEZ laranja atrás); arrancar_folha(folhas[i], t) vira o mês (fim de ano, prazos, tempo) | ![](vitrine/calendario.png) |
| ampulheta | `ampulheta(loc, esc=1.0) -> (raiz, cima, baixo)` | ampulheta com areia laranja; anime cima.scale 1->0 e baixo.scale 0->1, vire a raiz (tempo, prazo, espera) | ![](vitrine/ampulheta.png) |
| bateria | `bateria(loc, esc=1.0) -> (raiz, carga)` | bateria gigante de rede (contêiner BESS) com medidor de carga laranja na frente; anime carga.scale z (0.05 vazia -> 1 cheia) (energia, armazenamento, solar) | ![](vitrine/bateria.png) |
| painel_solar | `painel_solar(loc, esc=1.0) -> (raiz, vidro)` | painel solar inclinado virado para a câmera (energia solar, telhado, usina solar) | ![](vitrine/painel_solar.png) |
| turbina_eolica | `turbina_eolica(loc, esc=1.0) -> (raiz, rotor)` | aerogerador de 3 pás virado para a câmera; girar(rotor, t0, t1, voltas) gira as pás (vento, eólica, Nordeste) | ![](vitrine/turbina_eolica.png) |
| mesa_trabalho | `mesa_trabalho(loc, esc=1.0) -> (raiz, tela)` | mesa de escritório com monitor e cadeira vazia; anime a tela (grafite = desligada, frio = ligada) (trabalho, CLT, home office) | ![](vitrine/mesa_trabalho.png) |
| sol | `sol(loc, r=0.7) -> raiz` | sol low-poly creme com raios; mova a raiz para fazer o arco do dia (meio-dia, solar, horário) | ![](vitrine/sol.png) |
| tornado | `tornado(loc, esc=1.0) -> (raiz, funil)` | funil de tornado com nuvem-mãe escura e poeira na base; girar(funil, t0, t1, voltas, eixo=2) e mova a raiz (tempestade, clima extremo, vento) | ![](vitrine/tornado.png) |
| arvore_solta | `arvore_solta(loc, esc=1.0, nome='arv', tipo='copa') -> raiz` | árvore animável (pivô na base); tombar(arv, t, direcao_graus) derruba para um lado (tornado, ventania, desmatamento) | ![](vitrine/arvore_solta.png) |
| piscina | `piscina(loc, esc=1.0) -> (raiz, agua)` | piscina em corte; anime agua.scale z (0.02 vazia, 1 cheia) (água, peso, construção) | ![](vitrine/piscina.png) |
| predio_corte | `predio_corte(loc, andares=8, pe=0.9) -> (raiz, pilares, altura)` | esqueleto de prédio com lajes e pilares; pinte os pilares com trocar_cor (construção, estrutura, peso) | ![](vitrine/predio_corte.png) |
| escudo | `escudo(loc, esc=1.0, cor='destaque') -> raiz` | escudo de futebol genérico, sem clube real (times, licença, marca) | ![](vitrine/escudo.png) |
| mesa_pingue | `mesa_pingue(loc, esc=1.0) -> (raiz, rede)` | mesa de tênis de mesa (2,74 m, comprimento em x) com linhas e rede (tênis de mesa, esporte olímpico) | ![](vitrine/mesa_pingue.png) |
| raquete | `raquete(loc, esc=1.0) -> (raiz, lamina)` | raquete de tênis de mesa em pé, de frente para -y, borracha alerta (tênis de mesa, giro, efeito) | ![](vitrine/raquete.png) |
| ator_mocap | `ator_mocap(loc, esc=1.0) -> (raiz, corpo, marcadores)` | ator de captura de movimentos em pose T, macacão escuro com bolinhas (marcadores); sumir(corpo) deixa só as bolinhas (mocap, games, cinema, animação) | ![](vitrine/ator_mocap.png) |
| esqueleto | `esqueleto(loc, esc=1.0) -> (raiz, ossos, juntas)` | esqueleto digital em pose T, ossos creme e juntas laranja, mesmas posições do ator_mocap (mocap, animação, corpo) | ![](vitrine/esqueleto.png) |
| monstro | `monstro(loc, esc=1.0) -> raiz` | criatura genérica em pose T com chifres e garras, mesmo esqueleto do ator_mocap (vilão, personagem de game, fantasia) | ![](vitrine/monstro.png) |
| camera_mocap | `camera_mocap(loc, mira, esc=1.0) -> (raiz, anel)` | câmera infravermelha apontada para `mira`, anel de LEDs animável (mocap, rastreamento, visão computacional); pontos prontos em trelica_mocap(n=12) | ![](vitrine/camera_mocap.png) |
| trofeu | `trofeu(loc, esc=1.0, cor='destaque') -> (raiz, taca)` | troféu genérico de duas alças, sem imitar estatueta real (prêmios, Jogo do Ano, campeão) | ![](vitrine/trofeu.png) |
| lua | `lua(loc, r=1.0) -> (raiz, corpo)` | Lua com mares e crateras; cores(corpo, [(t, 'creme')]) deixa mais brilhante (superlua, eclipse, marés, astronomia) | ![](vitrine/lua.png) |
| orbita | `orbita(centro, a=4.0, b=3.2, n=40) -> (raiz, pontos)` | órbita oval tracejada no plano x-z (de frente); Terra no foco (z + sqrt(a²-b²)); ponto_orbita(centro, a, b, ang) e percorrer(o, centro, a, b, t0, t1, ang0, ang1) levam a peça pela órbita (ang 0 = mais perto) | ![](vitrine/orbita.png) |
| poltrona | `poltrona(loc)` | poltrona de cinema virada para o fundo (+y) (cinema, teatro, plateia) | ![](vitrine/poltrona.png) |
| balde_pipoca | `balde_pipoca(loc, esc=1.0) -> (raiz, pipocas)` | balde de pipoca listrado creme e laranja (cinema, comida, preço) | ![](vitrine/balde_pipoca.png) |
| ingresso | `ingresso(loc, partes=((fração, cor), ...), larg=4.0, alt=1.8) -> (raiz, fatias)` | ingresso em pé já cortado em fatias proporcionais; mova as fatias (divisão de dinheiro, bilheteria, show) | ![](vitrine/ingresso.png) |
| musaranho | `musaranho(loc, esc=1.0, cor='destaque_escuro', rot_z=0) -> (raiz, pelo)` | musaranho de perfil, focinho para +x; `pelo` = lista de partes para cores() (animais, espécie nova, roedores e afins) | ![](vitrine/musaranho.png) |
| cranio | `cranio(loc, esc=1.0, rot_z=0) -> (raiz, dentes)` | crânio de bicho pequeno de perfil, focinho para +x; anime a cor dos dentes com cores() (biologia, fósseis, espécies) | ![](vitrine/cranio.png) |
| microscopio | `microscopio(loc, esc=1.0) -> raiz` | microscópio de bancada (laboratório, ciência, saúde) | ![](vitrine/microscopio.png) |
| armadilha | `armadilha(loc, esc=1.0) -> (raiz, porta)` | caixa de captura viva, boca para -x; porta.rotation_euler y: radianos(-85) aberta, 0 fechada (pesquisa de campo, animais) | ![](vitrine/armadilha.png) |
| arvore_parentesco | `arvore_parentesco(loc, esc=1.0) -> (raiz, novo, ponta)` | árvore de parentesco com um galho novo laranja; surgir(novo, t) (evolução, DNA, espécies, famílias) | ![](vitrine/arvore_parentesco.png) |
| chama | `chama(loc, esc=1.0) -> raiz` | labareda low-poly com pivô na base; tremer(raiz, t0, t1) faz tremular (fogo, incêndio, calor, queimada) | ![](vitrine/chama.png) |
| bombeiro | `bombeiro(loc, esc=1.0, rot_z=0)` | bombeiro genérico com capacete e faixas (incêndio, resgate, emergência) | ![](vitrine/bombeiro.png) |
| escombros | `escombros(loc, esc=1.0) -> (raiz, brasas, tampa)` | monte de escombros aberto na frente com brasas no miolo; cores(brasa, ...) apaga/acende, mova a tampa para abrir o vão (incêndio, demolição, obra) | ![](vitrine/escombros.png) |
| aliancas | `aliancas(loc, esc=1.0) -> (raiz, pedra)` | par de alianças entrelaçadas em pé, de frente para -y; pedrinha creme no alto (casamento, união, parceria, acordo) | ![](vitrine/aliancas.png) |
| ventilador | `ventilador(loc, esc=1.0, rot_z=0) -> (raiz, rotor, motor)` | ventilador de pé, de frente para -y; girar(rotor, t0, t1, voltas) gira as pás, motor muda de cor (calor, verão, casa, energia) | ![](vitrine/ventilador.png) |

## Elementos de explicação

| Chamada | O que faz |
|---|---|
| `rotulo(t, fim, texto)` | texto amarelo com borda preta no topo (o 1º é o gancho_rotulo) |
| `chip(t, fim, '● Texto', cor)` | selo de status branco com bolinha (vermelho, verde, amarelo, azul) |
| `foco(loc, t0, t1)` | losango amarelo flutuando sobre o objeto em destaque |
| `contador(rotulo, marcas)` | contador no canto para vídeos em lista (PASSO 2/5) |
| `terminal(t, fim, texto)` | janela de terminal com digitação (temas de tecnologia) |

## Animações

`surgir(o, t)` · `sumir(o, t)` · `subir_do_chao(o, t)` · `mover(o, t0, t1, ate)` · `voar(o, t0, dur, ate)` · `piscar(o, t)` · `trocar_cor(o, t, cor)` · `cores(o, [(t, cor), ...])` · `crescer_cabo(o, t0, t1)` · `fluir(lista, t0, t1)` · `estourar(raiz, t)` · `girar(o, t0, t1, voltas, eixo)` · `tombar(arv, t, direcao)` · `camera([(t, pos, alvo[, lente])])`

## Sons (`assets/sons/`, chame `som(t, nome)`; as animações já tocam o seu)

| Nome | Quando usar |
|---|---|
| pop | objeto surgindo (padrão de surgir()) |
| sobe | algo subindo do chão / crescendo |
| whoosh | troca de plano de câmera |
| thud | objeto pesado pousando (cofre, caixa) |
| clunk | trava, cadeado, encaixe mecânico |
| alerta | perigo, invasão, erro |
| ding | conexão, sinal, ideia |
| moeda | uma moeda / um pagamento |
| moedas | várias moedas / dinheiro em movimento |
| assinatura | marca sonora do perfil (início de todo vídeo) |

## Músicas (`assets/musica/<clima>/`, escolhida pelo `clima` do roteiro)

- **curiosidade**: curiosidade_01.mp3
- **epico**: epico_01.mp3
- **leve**: leve_01.mp3
- **tensao**: tensao_01.mp3

## Fontes

- Lilita One (OFL) — legenda, rótulos e selos. Licença em `assets/LICENCAS/`.

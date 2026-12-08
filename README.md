# Elemental Chaos

Roguelike de sobrevivência 2D, visto de cima, desenvolvido em **Python + Pygame** como projeto final de **Programação com Objectos**.

Sobrevive a vagas de inimigos cada vez mais fortes. Os ataques são automáticos: tu escolhes o caminho e as melhorias. O que torna o jogo diferente é o **sistema elemental**:

- **Reações elementais**: um inimigo Molhado atingido por um Raio conduz eletricidade para os vizinhos, um inimigo Congelado atingido por Terra estilhaça, e há mais para descobrir.
- **Fusões elementais**: quando tens dois elementos ao nível 2, podem fundir-se numa habilidade nova e muito mais forte (Tornado de Fogo, Chuva de Meteoros, Nevasca, …).
- **Codex Elemental**: tudo o que descubres fica guardado entre partidas (fusões e reações descobertas, melhores runs e definições).

---

## Capturas de ecrã

<p align="center">
  <img src="docs/screenshots/main-menu.png" width="49%" alt="Menu principal de Elemental Chaos">
  <img src="docs/screenshots/element-selection.png" width="49%" alt="Ecrã de seleção do elemento inicial">
</p>
<p align="center">
  <img src="docs/screenshots/gameplay-mirewood-swamp.png" width="49%" alt="Partida no bioma Mirewood Swamp">
  <img src="docs/screenshots/gameplay-ember-wastes.png" width="49%" alt="Partida no bioma Ember Wastes">
</p>

## 1. Apresentação

| Item | Detalhe |
|------|---------|
| **Nome** | Elemental Chaos |
| **Descrição** | Jogo de sobrevivência tipo "survivors-like": ondas de inimigos, ataques automáticos e progressão dentro de cada partida |
| **Género** | Roguelike / survivors-like 2D (vista de cima) |
| **Objetivo principal** | Sobreviver o maior tempo possível enquanto a dificuldade aumenta; cada 5 minutos aparece um boss |
| **Tecnologias** | Python 3.9+, pygame-ce (gráficos, áudio e interface gerados por código) |
| **Estado** | Versão funcional completa com 55 testes automáticos |

### Características principais

- Seis elementos base com comportamento próprio: Fogo, Água, Raio, Gelo, Terra e Vento
- Sete reações elementais automáticas entre estados e elementos
- Dez fusões elementais desbloqueáveis ao possuir dois elementos ao nível 2 ou mais
- Quatro raridades de melhoria: Common, Rare, Epic e Legendary
- Catorze tipos de inimigos, incluindo boss com seis padrões de ataque e fase enfurecida
- Arena com cinco biomas, rochas como cobertura e terrenos perigosos (lava, pântano, geada)
- Pontos de interesse: santuários com bênçãos temporárias e baús guardados
- Gravação de progresso em ficheiro JSON (Codex, Hall of Fame, definições)
- Som e gráficos do jogo gerados por código; as capturas de ecrã estão incluídas neste README

### Principais mecânicas

- **Movimento**: WASD ou setas; os ataques disparam automaticamente contra o inimigo mais próximo
- **Experiência**: apanha cristais de XP largados pelos inimigos para subir de nível
- **Progressão**: em cada nível escolhes 1 de 3 cartas de melhoria (estatísticas, novo elemento, nível de elemento, fusão ou cura)
- **Combate e colisão**: projéteis, zonas de efeito, dano de contacto e knockback
- **Estados**: Burning, Wet, Frozen, Slowed, Electrified — e reações que se desencadeiam automaticamente
- **Derrota**: quando a vida chega a zero, vê o resumo da partida e podes gravar o teu nome no Hall of Fame

---

## 2. Requisitos e dependências

- **Python**: 3.9 ou mais recente (testado com Python 3.13)
- **Biblioteca externa**: `pygame-ce>=2.4` (versão mantida pela comunidade do pygame; ainda se importa como `import pygame`)
- Em Python ≤ 3.12 também funciona com o pygame clássico (`pip install pygame`), mas não instale as duas versões ao mesmo tempo

Os gráficos, sons, partículas e a interface do jogo são gerados por código — não são necessários ficheiros de assets externos para executar o jogo. As imagens acima são apenas capturas de ecrã.

---

## 3. Instalação

A partir de uma clonagem do repositório:

```bash
# 1. Clonar o repositório
git clone <URL-do-repositorio>
cd ElementalChaos

# 2. Criar ambiente virtual
python -m venv .venv

# 3. Ativar o ambiente virtual
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# Windows (cmd):
.venv\Scripts\activate.bat
# Linux / macOS:
source .venv/bin/activate

# 4. Instalar dependências
pip install -r requirements.txt
```

O ambiente virtual é opcional, mas recomendado. Os ficheiros gerados pelo jogo (`save_data.json`, `crash.log`) e a pasta `__pycache__` estão já no `.gitignore`.

---

## 4. Como iniciar o jogo

A partir da pasta do projeto, com o ambiente virtual ativado:

```bash
python main.py
```

No Windows, se o comando `python` não for reconhecido, use `py main.py`.

O ficheiro de entrada é `main.py`. Deve ser executado a partir da pasta raiz do projeto para que os caminhos internos (ficheiro de gravação, etc.) funcionem corretamente. Não existem argumentos obrigatórios.

---

## 5. Como jogar

### Objetivo

Sobreviver o maior tempo possível. A dificuldade aumenta continuamente: mais inimigos, mais vida e mais variedade com o passar dos minutos. Cada 5 minutos aparece um **boss**; ao derrotá-lo, deixa um **Núcleo Elemental** (cura total e uma escolha garantida de melhoria Epic ou melhor). Quando a tua vida chega a zero, a partida termina e podes gravar o teu nome no **Hall of Fame**.

### Controlos

| Ação | Teclas / rato |
|------|---------------|
| Mover | `W` `A` `S` `D` ou setas |
| Atacar | automático (os teus elementos disparam sozinhos) |
| Pausa / despausa | `Esc` ou `P` (o jogo também pausa sozinho se a janela perder o foco) |
| Escolher melhoria (nível alto) | `1` `2` `3`, setas + `Enter`, ou clique na carta |
| Menus | setas + `Enter`, ou clique com o rato |
| Digitar nome (Game Over) | letras, números, espaço, `-` e `_`; máximo de 12 carateres |

### Fluxo de uma partida

1. No ecrã inicial, escolhe o **elemento inicial** (Fogo, Água, Raio, Gelo, Terra, Vento ou *Random*).
2. Os inimigos aparecem à tua volta e largam **cristais de XP**. Apanha-os para subir de nível.
3. Em cada nível escolhes **1 de 3 cartas** de melhoria, com raridade *Common*, *Rare*, *Epic* ou *Legendary* (quanto mais rara, mais forte e menos frequente).
4. A cada **5 minutos** aparece um **boss** com vários padrões de ataque. Ao morrer deixa um **Núcleo Elemental**: cura total e uma escolha garantida *Epic* ou melhor.
5. Quando morres, vês o resumo da partida e podes gravar o teu nome no **Hall of Fame**.

### Elementos

| Elemento | Ataque | Estado que causa | Melhoria própria |
|----------|--------|------------------|------------------|
| Fogo | Bolas de fogo que explodem | **Burning** (dano ao longo do tempo) | Dano de fogo |
| Água | Projéteis perfurantes | **Wet** | Duração do Wet |
| Raio | Raio instantâneo em cadeia | **Electrified** (+20% dano recebido) | Nº de saltos |
| Gelo | Leque de estilhaços | **Slowed**; 3 acertos → **Frozen** | Duração do abrandamento |
| Terra | Pedregulhos pesados | Dano elevado e empurrão | Força do empurrão |
| Vento | Lâminas rápidas na direção do movimento | Perfuram vários inimigos | Velocidade das lâminas |

### Reações elementais (automáticas)

Quando atinges um inimigo que já tem um estado com um elemento diferente, ocorre uma reação:

| Estado no inimigo | + Elemento | Reação |
|-------------------|------------|--------|
| Wet | Raio | **Conduction**: a eletricidade salta para até 5 inimigos |
| Burning | Vento | **Wildfire**: o fogo espalha-se aos vizinhos |
| Frozen | Terra | **Shatter**: dano ×2,5 e explosão de gelo |
| Wet | Gelo | **Flash Freeze**: congela instantaneamente |
| Burning | Água | **Steam Burst**: nuvem de vapor que causa dano |
| Burning | Raio | **Overload**: explosão de fogo |
| Frozen | Fogo | **Melt**: dano ×2 |

### Fusões

Quando tens dois elementos ao nível 2 ou mais, a respetiva **fusão** pode aparecer como carta de melhoria. Cada fusão é uma habilidade poderosa com cooldown próprio, e pode ser melhorada em dano, cooldown, área e número de impactos.

| Combinação | Fusão | Efeito |
|------------|-------|--------|
| Fogo + Vento | Fire Tornado | Tornados que queimam e puxam inimigos para o olho |
| Fogo + Terra | Meteor Shower | Meteoros com explosão e cratera a arder |
| Fogo + Água | Steam Explosion | Explosão no maior grupo + nuvem de vapor |
| Água + Raio | Electric Storm | Chuva molha os inimigos; os molhados conduzem arcos entre si |
| Água + Gelo | Blizzard | Tempestade gelada à volta do jogador |
| Terra + Raio | Magnetic Field | Junta os inimigos e depois descarrega |
| Terra + Vento | Sandstorm | Grande zona de areia em movimento |
| Gelo + Terra | Crystal Spikes | Linhas de cristais a sair do chão |
| Gelo + Raio | Frozen Thunder | Raios que congelam; o Raio base passa a arrefecer |
| Vento + Raio | Thunderstorm | Nuvem que lança raios dentro da sua área |

Todas as fusões e reações descobertas ficam guardadas no **Codex Elemental**, acessível a partir do menu principal.

### Inimigos

Básico (muitos e lentos) · Rápido · Tanque (muita vida) · À distância (mantém distância e dispara) · Elite (brilhante, investe contra o jogador, dá muito XP) · Além destes, encontrará tipos especiais: Bomber (explode ao chegar perto), Slime (rebenta em pequenos slimes), Lancer (carrega após linha de aviso), Sniper (mira com laser), Mender (cura inimigos próximos), Burrower (entrava e erupte debaixo de ti), Wisp (voador elemental) e Boss (barra de vida, padrões variados, enfurece abaixo de 50% da vida).

A dificuldade (frequência, vida, velocidade e variedade) sobe de forma contínua, sem saltos bruscos.

### Vitória e derrota

- **Não há vitória final**: o objetivo é sobreviver o máximo possível e fazer a melhor pontuação no Hall of Fame (classificado por tempo de sobrevivência e número de abates).
- **Derrota**: quando a tua vida chega a zero. Vês então o resumo da partida (tempo, abates, nível, bosses, reações, fusões) e podes gravar o teu nome no Hall of Fame.

---

## 6. Estrutura de ficheiros

```
ElementalChaos/
├── main.py                 # Ponto de entrada e tratamento de erros inesperados
├── game.py                 # Game: janela, ciclo principal e pilha de cenas
├── scenes.py               # Ecrãs (menu, jogo, nível alto, pausa, game over, codex, definições, …)
├── settings.py             # Constantes e valores de equilíbrio do jogo
├── world.py                # World: uma partida completa (objetos, colisões, dano, progressão)
├── player.py               # Player e PlayerStats (jogador, XP, vida, elementos, fusões)
├── elements.py             # Element abstrato + 6 elementos (armas automáticas)
├── fusions.py              # Fusion abstrato + 10 fusões + tabela FUSION_RECIPES
├── upgrades.py             # Upgrade abstrato + 7 tipos + UpgradePool (rolagem de cartas)
├── enemies.py              # Enemy abstrato + 14 tipos de inimigos + WaveDirector
├── projectiles.py          # Projéteis do jogador e dos inimigos
├── pickups.py              # Cristais de XP, cura, íman e Núcleo Elemental
├── poi.py                  # Pontos de interesse: santuários e baús
├── arena.py                # Arena: biomas, rochas e terrenos perigosos
├── reactions.py            # Reaction abstrato + 7 reações + ReactionSystem
├── status.py               # StatusEffect abstrato + 5 estados + StatusSet
├── spatial.py              # SpatialGrid (colisões rápidas com muitos inimigos)
├── events.py               # GameEvent e EventQueue (ponte lógica → apresentação)
├── save_manager.py         # SaveManager, RunRecord, GameSettings (gravação JSON)
├── renderer.py             # Camera e WorldRenderer (desenho do mundo)
├── particles.py            # Partículas, números de dano e EffectsDirector
├── ui.py                   # Fontes, botões, menus, HUD, ícones e cartas de melhoria
├── gfx.py                  # Utilitários de desenho procedural (brilhos, círculos, polígonos)
├── audio.py                # SoundBank (sons sintetizados por código)
├── requirements.txt        # Dependência: pygame-ce>=2.4
├── README.md               # Este ficheiro
├── save_data.json          # Gerado na primeira execução (Codex, Hall of Fame, definições)
├── crash.log               # Apenas se ocorrer um erro inesperado
├── tests/
│   ├── test_game_logic.py  # Testes de estado, inimigos, reações, fusões, melhorias e gravação
│   └── test_new_features.py # Testes dos novos inimigos, mapa e feedback visual
└── __pycache__/            # Ficheiros compilados (gerados automaticamente)
```

---

## 7. Arquitetura e funcionamento interno

O jogo está dividido em duas camadas que nunca se misturam:

**Camada lógica (sem desenho)**: `World`, `Player`, elementos, inimigos, projéteis, zonas, reações, estados, `Arena`, `WaveDirector`, `ReactionSystem`, `SpatialGrid` e `EventQueue`. Esta camada move o tempo, resolve colisões e dano, e emite mensagens (`GameEvent`) sobre o que aconteceu — nunca desenha nada nem toca no som diretamente.

**Camada de apresentação (sem regras de jogo)**: `Game`, pilha de `Scene`s, `WorldRenderer`, `Camera`, `EffectsDirector`, `HUD` e os widgets de UI. Lê os eventos da camada lógica e transforma-os em partículas, números de dano, tremor de ecrã e sons.

### Como decorre uma partida

1. `main.py` cria a janela Pygame e arranca o `Game`.
2. O `Game` carrega as definições guardadas (`save_data.json`), inicia o banco de sons e push da cena `MainMenuScene` numa pilha de cenas (máquina de estados).
3. Ao iniciar uma partida, cria-se um `World` com o elemento escolhido. A partir daí, o ciclo principal repete a cada frame:
   - Lê o delta time (limitado a 1/20 s para evitar saltos em caso de lentidão)
   - Processa eventos do Pygame (teclado, rato, janela)
   - Chama `world.update(dt, direção)`: move o jogador, atualiza inimigos, projéteis, zonas, pickups, colisões, dano, spawn de inimigos e progressão
   - Desenha o mundo e a HUD, e faz `pygame.display.flip()`
4. As melhorias e as reações são escolhidas através de cenas sobrepostas (`LevelUpScene`, `PauseScene`, etc.) que não interrompem o mundo por baixo.

### Detalhes técnicos relevantes

- **Delta time** em todos os movimentos, com clamp a 1/20 s
- **SpatialGrid**: tabela de dispersão espacial para que as colisões só testem inimigos das células próximas (centenas de inimigos em poucos milissegundos por frame)
- **Event-driven**: a lógica emite `GameEvent`s ("inimigo atingido", "reação", "morte") e o `EffectsDirector` consome-os para criar efeitos visuais e sons
- **Data-driven**: as fusões são uma tabela (`FUSION_RECIPES`); adicionar uma fusão nova requer apenas escrever a subclasse e uma linha na tabela
- **Gravação atómica**: o ficheiro JSON é escrito num ficheiro temporário e substituído com `os.replace`; ficheiros corrompidos são renomeados para `.corrupt.json` e substituídos por valores predefinidos sem crash

### Diagrama de arquitectura (camadas)

```mermaid
graph TD
    subgraph Lógica["Lógica do jogo (sem desenho)"]
        World[World: partida, objetos e regras]
        Player[Player + PlayerStats]
        Elements[Elementos: armas automáticas]
        Enemies[Inimigos + WaveDirector]
        Projectiles[Projéteis]
        Zones[Zonas / AreaEffect]
        Reactions[ReactionSystem + reações]
        Status[Statuses + StatusSet]
        Arena[Arena: biomas, rochas, terreno]
        Grid[SpatialGrid: colisões rápidas]
        Events[EventQueue: GameEvent]
    end
    subgraph Apresentação["Apresentação (sem regras de jogo)"]
        Game[Game: janela + ciclo principal]
        Scenes[Pilha de Scene: máquina de estados]
        Renderer[WorldRenderer + Camera]
        Effects[EffectsDirector: partículas, sons, shake]
        HUD[HUD e interface]
    end
    World --> Events
    Events --> Effects
    Game --> Scenes
    Scenes --> World
    Scenes --> Renderer
    Scenes --> HUD
    Renderer --> World
    Effects --> Game
```

---

## 8. Diagrama de classes

O diagrama abaixo reflete as classes realmente implementadas. Seta com triângulo (`<|--`) indica herança; seta normal indica "tem / usa".

```mermaid
classDiagram
    direction LR
    class World {
        -_enemies: list~Enemy~
        -_projectiles: list~Projectile~
        -_effects: list~AreaEffect~
        -_pickups: list~Pickup~
        -_pois: list~PointOfInterest~
        -_player: Player
        -_director: WaveDirector
        -_reactions: ReactionSystem
        -_grid: SpatialGrid
        -_events: EventQueue
        -_arena: Arena
        +update(dt, direction)
        +damage_enemy(enemy, amount, element)
        +explode(pos, radius, damage, element)
        +chain_lightning(...)
        +summary() dict
    }
    class Player {
        -_hp
        -_elements: dict~str, Element~
        -_fusions: dict~str, Fusion~
        -_stats: PlayerStats
        +move(direction, dt)
        +take_damage(amount) bool
        +add_xp(amount) int
        +add_element(id)
        +add_fusion(recipe)
    }
    class PlayerStats {
        -_damage_mult
        -_move_speed
        +improve(stat, amount)
    }
    class Element {
        <<abstract>>
        -_level
        +update(dt, world, player)
        +fire(world, player)*
    }
    class Fusion {
        <<abstract>>
        -_recipe: FusionRecipe
        +update(dt, world, player)
        +activate(world, player)*
    }
    class FusionRecipe {
        +fusion_id
        +elements: frozenset
        +is_eligible(player) bool
    }
    class Enemy {
        <<abstract>>
        -_hp
        -_statuses: StatusSet
        +behave(dt, world, mult)*
        +take_damage(amount)
        +apply_status(effect)
        +on_death(world)*
    }
    class StatusEffect {
        <<abstract>>
        +tick(dt)
        +speed_multiplier()
    }
    class StatusSet
    class Reaction {
        <<abstract>>
        +matches(enemy, element)
        +trigger(world, enemy, damage)*
    }
    class ReactionSystem
    class Projectile {
        +update(dt)
        +on_hit(enemy, world)
    }
    class AreaEffect {
        <<abstract>>
        +update(dt, world)
        +move(dt, world)
        +on_tick(world)
    }
    class Pickup {
        <<abstract>>
        +on_collect(player, world)*
    }
    class Upgrade {
        <<abstract>>
        +title()*
        +description()*
        +apply(player, world)*
    }
    class UpgradePool
    class SaveManager
    class RunRecord
    class GameSettings
    class GameEvent
    class EventQueue
    class SpatialGrid
    class Arena
    class WaveDirector
    class Scene {
        <<abstract>>
        +handle_event(event)*
        +draw(surface)*
    }
    class Game {
        +push(scene)
        +pop()
        +switch(scene)
        +run()
    }
    class WorldRenderer
    class Camera
    class EffectsDirector
    class HUD
    class SoundBank

    World "1" --> "1" Player
    World "1" --> "*" Enemy
    World "1" --> "*" Projectile
    World "1" --> "*" AreaEffect
    World "1" --> "*" Pickup
    World "1" --> "*" PointOfInterest
    World --> ReactionSystem
    World --> WaveDirector
    World --> SpatialGrid
    World --> EventQueue
    World --> Arena
    Player --> PlayerStats
    Player "1" --> "*" Element
    Player "1" --> "*" Fusion
    Fusion --> FusionRecipe
    Enemy --> StatusSet
    StatusSet "1" --> "*" StatusEffect
    ReactionSystem "1" --> "*" Reaction
    UpgradePool ..> Upgrade : cria

    Element <|-- FireElement
    Element <|-- WaterElement
    Element <|-- LightningElement
    Element <|-- IceElement
    Element <|-- EarthElement
    Element <|-- WindElement

    Enemy <|-- BasicEnemy
    Enemy <|-- FastEnemy
    Enemy <|-- TankEnemy
    Enemy <|-- RangedEnemy
    Enemy <|-- EliteEnemy
    Enemy <|-- BossEnemy
    Enemy <|-- BomberEnemy
    Enemy <|-- SplitlingEnemy
    Enemy <|-- SlimeEnemy
    Enemy <|-- LancerEnemy
    Enemy <|-- SniperEnemy
    Enemy <|-- MenderEnemy
    Enemy <|-- BurrowerEnemy
    Enemy <|-- WispEnemy

    StatusEffect <|-- Burning
    StatusEffect <|-- Wet
    StatusEffect <|-- Frozen
    StatusEffect <|-- Slowed
    StatusEffect <|-- Electrified

    Reaction <|-- Conduction
    Reaction <|-- Wildfire
    Reaction <|-- Shatter
    Reaction <|-- FlashFreeze
    Reaction <|-- SteamBurst
    Reaction <|-- Overload
    Reaction <|-- Melt

    Projectile <|-- Fireball
    Projectile <|-- WaterBolt
    Projectile <|-- IceShard
    Projectile <|-- Rock
    Projectile <|-- WindBlade
    Projectile <|-- EnemyBullet

    AreaEffect <|-- SteamCloud
    AreaEffect <|-- FireTornado
    AreaEffect <|-- Meteor
    AreaEffect <|-- ElectricStormAura
    AreaEffect <|-- BlizzardAura
    AreaEffect <|-- MagneticField
    AreaEffect <|-- Sandstorm
    AreaEffect <|-- CrystalSpike
    AreaEffect <|-- ThunderCloud
    AreaEffect <|-- EnemyHazard

    Pickup <|-- XPGem
    Pickup <|-- HealOrb
    Pickup <|-- Magnet
    Pickup <|-- ElementalCore

    Upgrade <|-- StatUpgrade
    Upgrade <|-- NewElementUpgrade
    Upgrade <|-- ElementLevelUpgrade
    Upgrade <|-- ElementSpecialUpgrade
    Upgrade <|-- FusionUnlockUpgrade
    Upgrade <|-- FusionStatUpgrade
    Upgrade <|-- HealUpgrade

    Scene <|-- MainMenuScene
    Scene <|-- ElementSelectScene
    Scene <|-- PlayScene
    Scene <|-- LevelUpScene
    Scene <|-- PauseScene
    Scene <|-- GameOverScene
    Scene <|-- CodexScene
    Scene <|-- HowToPlayScene
    Scene <|-- SettingsScene
    Scene <|-- HallOfFameScene

    Game "1" --> "*" Scene
    Game --> SaveManager
    Game --> SoundBank
    PlayScene --> World
    PlayScene --> WorldRenderer
    PlayScene --> Camera
    PlayScene --> EffectsDirector
    PlayScene --> HUD
    PlayScene --> UpgradePool
```

As subclasses de `Fusion` (Fire Tornado, Meteor Shower, Steam Explosion, Electric Storm, Blizzard, Magnetic Field, Sandstorm, Crystal Spikes, Frozen Thunder, Thunderstorm) seguem o mesmo padrão: cada uma herda `Fusion` e implementa `activate()`.

---

## 9. Utilização de Inteligência Artificial

Durante o desenvolvimento deste projeto, foram utilizadas ferramentas de Inteligência Artificial como **apoio** nas seguintes tarefas:

1. **Áudio:** apoio na geração e criação dos recursos sonoros do jogo.
2. **Gráficos:** apoio na geração e criação de recursos gráficos.
3. **Arquitetura:** apoio na definição, organização e melhoria da estrutura de pastas e ficheiros.
4. **Diagramas:** apoio na análise, organização e melhoria dos diagramas de classes.

A IA foi utilizada como **ferramenta de apoio ao desenvolvimento**, não como autora integral do projeto. A implementação, integração e validação do código foram realizadas pelo grupo de desenvolvimento.

---

## 10. Testes e resolução de problemas

### Executar os testes

O projeto inclui 55 testes automáticos (módulo `unittest`) que não abrem janela:

```bash
python -m unittest discover tests
```

### Verificar se o jogo está a funcionar

Execute `python main.py` a partir da pasta do projeto. Deve abrir uma janela de 1280×720 com o menu principal. Se não houver placa de som, o jogo corre em silêncio (erro de áudio não impede a execução).

### Problemas conhecidos e soluções

| Problema | Possível solução |
|----------|------------------|
| `Pygame is not installed` | Executar `pip install -r requirements.txt` |
| Janela não abre / aviso de renderer | Em ambientes sem acelerador gráfico, o Pygame pode avisar que não há "fast renderer"; o jogo continua a funcionar |
| Sem som | O banco de sons desativa-se silenciosamente se não houver dispositivo de áudio; o jogo continua a correr |
| Ficheiro de gravação corrompido | O ficheiro é renomeado para `save_data.corrupt.json` e o jogo recomeça com valores predefinidos |
| Nome no Game Over não aceita carateres | Só são permitidos letras, números, espaço, `-` e `_`, até 12 carateres |

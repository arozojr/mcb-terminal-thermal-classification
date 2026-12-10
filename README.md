# Classificação precoce de conexões em borne de minidisjuntor — dados e código

Dados e código da dissertação **"Detecção precoce de torque reduzido em conexões de minidisjuntores"** (F. A. de Albuquerque Júnior, PPGEEL/EST/UEA).

O repositório contém apenas os 16 ensaios usados na classificação (cabo de 2,5 mm², níveis T10, T50 e T100). A caracterização do cabo de 1,5 mm² e a seleção das características estão no repositório do artigo inicial: [mcb-terminal-thermal-transients](https://github.com/arozojr/mcb-terminal-thermal-transients).

## Conteúdo

| Arquivo | Descrição |
|---|---|
| `dados/leituras_1hz.csv` | Registros de 1 Hz dos 16 ensaios, de 60 s antes a 600 s depois do início do pulso |
| `dados/ensaios.csv` | Nível de torque, classe e instante de início do pulso de cada ensaio |
| `codigo/analise.py` | Calcula R_30:90 e A_90 e avalia a regressão logística ordinal por validação deixando um ensaio de fora |
| `codigo/testes.py` | Teste de H1 e comparação complementar entre M1 e M2 |
| `codigo/h2_permutacao_exata.py` | Teste exato de H2. Ver [método e colunas](REPRODUCAO_H2.md) |

### `dados/leituras_1hz.csv`

| Coluna | Unidade | Descrição |
|---|---|---|
| `id` | — | Ensaio (uma montagem do borne e um pulso de carga) |
| `t_s` | s | Tempo em relação ao comando de ligar o relé (`t_s = 0`, início do pulso) |
| `timestamp_local` | — | Data e hora do início do intervalo de 1 s (America/Manaus, UTC−4) |
| `volt_V`, `curr_A`, `power_W`, `pf` | V, A, W, — | Tensão, corrente, potência e fator de potência (PZEM-016); vazio nos poucos intervalos sem leitura do medidor |
| `temp_1_C`, `hum_1_pct` | °C, % | SHT40 Ch1, na superfície do cabo junto ao borne de saída |
| `temp_8_C`, `hum_8_pct` | °C, % | SHT40 Ch8, ar ambiente, a cerca de 1 m do Ch1 |
| `load_state` | — | Estado do relé no intervalo (ON/OFF) |
| `n_leituras_temp` | — | Número de leituras de temperatura (4 Hz) promediadas no intervalo |

Cada registro de 1 s é a média das leituras de 4 Hz de cada SHT40 no intervalo. O início do pulso é o registro de evento do comando do relé, e não a subida da corrente medida pelo PZEM-016, que aparece com atraso de 1 a 2 s.

### `dados/ensaios.csv`

`torque_pct` é o percentual do torque de referência de 2,5 N·m (T10 = 0,25 N·m, T50 = 1,25 N·m, T100 = 2,5 N·m). `classe_2` é a formulação em duas classes: apenas T100 é `apertado`; T10 e T50 são `torque_reduzido`. `inicio_pulso_local` é o instante do comando de ligar o relé.

## Bancada

Minidisjuntor monopolar de 10 A, curva C; cabo flexível de cobre/PVC de 2,5 mm² ligado ao borne sem terminal; carga resistiva de 1440 W (≈ 10 A); sensor Ch1 com *pad* térmico, suporte impresso em 3D encaixado no minidisjuntor e abraçadeiras. Cada ensaio: o borne é solto e reapertado até o torque do nível, ≈ 60 s sem carga, um pulso de 180 s e registro do resfriamento.

## Características

- `R_30:90`: inclinação de ΔT entre 30 e 90 s, por regressão linear sobre as médias de 1 s, dividida pelo I² médio entre 10 e 85 s, em m°C/(min·A²).
- `A_90`: ΔT médio entre 87 e 90 s dividido pelo mesmo I², em m°C/A².

ΔT é a temperatura do Ch1 menos a sua média nos 60 s de repouso antes do pulso.

As janelas incluem o início e excluem o fim. Com registros de 1 s, a rampa usa 30 a 89, a amplitude usa 87 a 89 e o denominador usa as correntes disponíveis de 10 a 84.

## Como reproduzir

Na raiz do repositório, use um ambiente virtual com Python 3.13 (conferido em 3.13.5). Os scripts sobrescrevem os respectivos CSVs. Confira se a execução terminou com sucesso antes de consultar os arquivos.

```bash
python -m pip install -r requirements.txt
python codigo/analise.py
python codigo/testes.py
python codigo/h2_permutacao_exata.py
```

O primeiro script grava `resultados/caracteristicas_por_ensaio.csv` e imprime o desempenho da regressão logística ordinal em três classes (T10, T50, T100) e em duas classes (apertado × torque reduzido), com a rampa e com rampa + A_90. As características são padronizadas dentro de cada partição de treinamento, e a saída é considerada inconclusiva quando a maior probabilidade fica abaixo de 0,6.

As duas primeiras colunas de desempenho usam todos os ensaios, sem abstenção. Na decisão binária, somam-se as probabilidades de T10 e T50 antes de aplicar o limiar.

| Características | 3 classes | 2 classes | Decididos com 0,6 (2 classes) |
|---|---|---|---|
| R_30:90 | 12/16 | 16/16 | 14 (14 certos) |
| R_30:90 + A_90 | 13/16 | 16/16 | 15 (15 certos) |

## Testes sem abstenção

- **H1** usa M1 (rampa). O script sorteia 1.000 permutações dos três rótulos na ordem de `ensaios.csv` (NumPy default_rng, semente 2026). Cada permutação refaz os 16 ajustes LOO. A decisão binária usa probabilidade de torque reduzido ≥ 0,5. A análise complementar em três classes usa a classe mais provável.
- `resultados/h1_1000.csv` registra a acurácia balanceada binária (ab2) e em três classes (ab3) por permutação. Para cada análise, conta-se quantas atingem ou superam o observado, com tolerância de 1e-12. Os valores observados são 1 e 0,755556, respectivamente. Em ambas, a contagem é zero e p = (0 + 1)/1.001. A ordem dos sorteios independe dos quatro processos de cálculo.
- **Comparação complementar** em três classes. M2 (rampa e A_90) corrige dois erros de M1 e introduz um erro. O teste exato unilateral de McNemar para melhora de M2 resulta em p = 0,50.
- **H2** usa o script separado e grava `resultados/h2_462.csv`. Mantendo T100 fixo, 81 das 462 atribuições atingem ou superam a acurácia balanceada observada de 63,33%. O teste exato inclui a atribuição observada e resulta em p = 0,175325.

Os testes interrompem a execução se o otimizador indicar falha de convergência. Nenhuma falha recebe acurácia zero. Os resultados descrevem esta amostra de 16 ensaios.

## Licença e citação

Dados: CC BY 4.0 (`dados/LICENSE.md`). Código: MIT (`LICENSE`). Ao usar, cite a dissertação.

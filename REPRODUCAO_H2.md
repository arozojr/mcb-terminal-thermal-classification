# H2 — discriminação entre T10 e T50

Esta implementação reproduz o teste descrito no Apêndice B da qualificação. Foi reconstruída a partir do método da dissertação e dos dados do repositório mcb-terminal-thermal-classification, revisão d78630d4e5437cf06c96cc599a4706e8a6a87be5.

## Execução

Mantenha codigo/analise.py, dados/ensaios.csv e dados/leituras_1hz.csv na estrutura do repositório. Na raiz, execute

    python -m pip install -r requirements.txt
    python codigo/h2_permutacao_exata.py

A execução sobrescreve resultados/h2_462.csv. Para esta hipótese, use a saída deste script. A indicação H2 em codigo/testes.py na revisão citada corresponde a uma comparação histórica por McNemar.

Ambiente de conferência com Python 3.13.5, NumPy 2.5.5, pandas 3.0.6, SciPy 1.18.1 e statsmodels 0.15.0.

## Método e resultado

A rampa é calculada a partir das leituras de 1 Hz, sem arredondamento intermediário. Os cinco rótulos T100 ficam fixos. Atribuem-se cinco rótulos T10 e seis T50 às onze montagens restantes de todas as 462 maneiras possíveis. Em cada atribuição, para cada uma dessas onze montagens, o modelo ordinal é ajustado nas demais quinze, com padronização calculada no treino. Para avaliar H2, compara-se P(T10) com P(T50), atribuindo T50 em caso de empate. Não há abstenção nesse teste.

A estatística é a média das taxas de acerto de T10 e T50. Para comparar empates sem arredondamento, o código usa 60 vezes essa média. O valor-p unilateral é a fração das atribuições com estatística maior ou igual à observada, incluindo a original. O código interrompe o teste se detectar falha de convergência ou estimativas inválidas.

Resultado esperado para a atribuição original: 3/5 em T10, 4/6 em T50, acurácia balanceada de 63,33% e p = 81/462 = 0,175325. A comparação é exploratória e não corrobora H2 ao nível de 5%.

## Colunas do CSV

- Exp_T10 identifica as cinco montagens rotuladas como T10. As demais montagens de torque reduzido recebem T50.
- original vale 1 para a atribuição observada.
- acertos_T10 e acertos_T50 são as contagens de acertos em cada nível.
- AB é a acurácia balanceada na escala de 0 a 1.
- AB_maior_ou_igual vale 1 quando AB é igual ou superior ao valor observado.

# Fonte chaveada flyback em DCM - Projeto 5

Projeto e simulacao de uma fonte chaveada isolada na topologia flyback, operando em modo de conducao descontinua (DCM), com transformador de relacao `n:1` e snubber RCD.

## Especificacoes

| Grandeza | Valor |
| --- | ---: |
| Tensao de entrada, `Vin` | 300 a 400 Vcc |
| Tensao de saida, `Vo` | 15 V |
| Potencia de saida, `Po` | 50 W |
| Frequencia de comutacao, `fs` | 50 kHz |
| Ondulacao maxima de saida, `DeltaVo` | 1% de `Vo` (150 mV) |
| Razao ciclica maxima | 40% |
| Tensao maxima no MOSFET | 800 V |
| Corrente de pico maxima no MOSFET | 5 A |
| Tensao de bloqueio maxima no diodo | 200 V |
| Corrente de pico maxima no diodo | 30 A |
| Capacitancia de saida do MOSFET, `Coss` | 10 pF |
| Indutancia de dispersao adotada | 2% de `Lm` |

Para os calculos foi considerada uma queda direta de 0,5 V no diodo de saida e uma eficiencia inicial estimada de 85%. A resistencia de canal do MOSFET foi desprezada no modelo teorico.

## Fluxo de projeto

### 1. Escolha da razao ciclica e da relacao de espiras

Foi escolhido `Dmax = 0,35` em `Vin = 300 V`, abaixo do limite do controlador. As faixas iniciais para a relacao de espiras foram calculadas por:

```text
n_min = (Vin_min / Vo) * Dmax / (1 - Dmax)
n_max = Vin_min / (Vo + Vd)
```

O resultado e `10,77 <= n <= 19,35`. Adotou-se `n = 12`, isto e, 12 espiras no primario para cada espira no secundario. A tensao de saida refletida ao primario e:

```text
Vp = n * (Vo + Vd) = 186 V
```

Essa escolha tambem respeita o bloqueio do diodo de saida. No pior caso analisado:

```text
Vd,bloqueio = Vo + Vin_max / n = 48,33 V < 200 V
```

### 2. Indutancia magnetizante e operacao em DCM

O limite de indutancia foi obtido pela energia transferida a cada periodo:

```text
Lp_max = eta * Vin_min^2 * Dmax^2 / (2 * Po * fs)
       = 1,874 mH
```

Foi usada uma margem de 30%, resultando em:

```text
Lm = 0,7 * Lp_max = 1,312 mH
```

A corrente de pico do primario, no extremo de 300 V, e:

```text
Ipk = Vin_min * Dmax / (Lm * fs) = 1,601 A
```

No secundario, `Id,pk = n * Ipk = 19,21 A`. Portanto, os limites de 5 A no MOSFET e 30 A no diodo sao atendidos.

O tempo de desmagnetizacao e aproximadamente 11,29 us. Somado ao tempo ligado de 7 us, permanece um intervalo sem corrente de cerca de 1,71 us dentro do periodo de 20 us, confirmando a operacao em DCM no ponto de 300 V.

### 3. Faixa de operacao do controle

Para manter 50 W, a razao ciclica foi calculada por:

```text
D(Vin) = sqrt(2 * Lm * fs * Po / (eta * Vin^2))
```

| `Vin` | `D` calculado |
| ---: | ---: |
| 300 V | 0,350 (35,0%) |
| 400 V | 0,220 (22,0%) |

Assim, a faixa de controle a plena carga e aproximadamente de 22% a 35%.

### 4. Capacitor de saida

O capacitor foi dimensionado pela carga fornecida durante o pulso triangular do diodo, limitando a ondulacao a 150 mV:

```text
Co >= 0,5 * td * (Id,pk - Io) / DeltaVo
Co >= 597 uF
```

Esse e o resultado do modelo analitico em [main.py](main.py). O esquema atual do LTspice usa `401,1 uF`; portanto, esse valor deve ser conferido pelas formas de onda antes de se afirmar o atendimento ao limite de 1%.

### 5. Projeto do snubber RCD

O procedimento segue a nota de aplicacao Fairchild AN-4147, *Design Guidelines for RCD Snubber of Flyback Converters*. A tensao de grampeamento foi escolhida como duas vezes a tensao de saida refletida sem a queda do diodo:

```text
Vsn = 2 * n * Vo = 360 V
Llk = 0,02 * Lm = 26,24 uH
```

Com `Vp = 186 V`, o tempo de conducao estimado do snubber e:

```text
ts = Llk * Ipk / (Vsn - Vp) = 0,241 us
```

A potencia, a resistencia e a capacitancia para uma ondulacao de 10% em `Vsn` sao:

```text
Psn = 0,5 * Vsn * ts * Ipk * fs = 3,48 W
Rsn = Vsn^2 / Psn = 37,27 kohm
Csn = Vsn / (DeltaVsn * sqrt(2) * fs * Rsn) = 3,79 nF
```

O resistor deve ter potencia nominal superior a 3,48 W, com margem termica adequada. A estimativa conservadora da tensao maxima no MOSFET e `Vin_max + Vsn = 760 V`, abaixo do limite de 800 V, mas com apenas 40 V de margem.

Considerando somente a perda do snubber, a eficiencia teorica e:

```text
eta_snubber = Po / (Po + Psn) = 93,50%
```

O arquivo [TRAFOLTSPICE.asc](LTSpice/TRAFOLTSPICE.asc) esta configurado com `Rsn = 53,2 kohm` e `Csn = 2,66 nF`. Esses valores mantem aproximadamente a mesma constante de tempo RC da proposta analitica, mas implicam outro ponto de dissipacao. Eles devem ser tratados como valores de simulacao a validar, e nao como substitutos diretos do par calculado acima.

## Simulacao no LTspice

O circuito inclui:

- fonte parametrizada entre 300 e 400 V;
- indutancia primaria de 1,312 mH;
- indutancia secundaria equivalente e acoplamento ideal;
- indutancia de dispersao de 26,24 uH;
- MOSFET `STW11NM80`;
- diodo de saida `RBR20NS60A`;
- diodo do snubber `MUR460`;
- `Coss = 10 pF` para tornar visivel a ressonancia em DCM;
- carga resistiva e capacitor de saida.

Para reproduzir a verificacao:

1. Abra [TRAFOLTSPICE.asc](LTSpice/TRAFOLTSPICE.asc) no LTspice.
2. Execute a analise transiente `.tran 0.03 uic`.
3. Simule separadamente com `VIN=300` e `VIN=400`; o arquivo esta atualmente salvo com `VIN=400`.
4. Em cada extremo, registre `Vds` e `Id` do MOSFET, alem da tensao e da corrente no diodo de saida.
5. Verifique os picos contra os limites da tabela, a ondulacao de `V(out)` e a existencia do intervalo de corrente nula que caracteriza DCM.
6. Confirme que a ressonancia do dreno nao leva `Vds` a valores negativos, evitando a polarizacao direta do diodo de corpo.
7. Meca a tensao media e a ondulacao no capacitor do snubber e a potencia media em `Rsn`; compare os resultados com os valores teoricos.

Os arquivos `.raw`, `.op.raw`, `.log` e `.plt` em `LTSpice/` sao resultados e configuracoes gerados pelo simulador. O log existente confirma a conclusao de uma analise transiente, mas nao contem medicoes automaticas dos esforcos; por isso, os graficos devem ser obtidos diretamente no LTspice.

## Script de calculo

O arquivo [main.py](main.py) implementa o dimensionamento, monta a tabela-resumo e gera formas de onda teoricas idealizadas para 300 e 400 V. Para executa-lo:

```powershell
python -m pip install numpy matplotlib pandas
python main.py
```

As curvas geradas pelo script sao aproximacoes por trechos. A validacao final deve usar o circuito transiente, incluindo a indutancia de dispersao e `Coss`.

## Resumo dos resultados

| Item | Resultado analitico | Limite |
| --- | ---: | ---: |
| Relacao de espiras | 12:1 | dentro de 10,77 a 19,35 |
| Razao ciclica | 22,0% a 35,0% | <= 40% |
| `Lm` | 1,312 mH | DCM |
| `Llk` | 26,24 uH | 2% de `Lm` |
| Pico de corrente no MOSFET | 1,60 A | <= 5 A |
| Pico de corrente no diodo | 19,21 A | <= 30 A |
| Bloqueio estimado do diodo | 48,33 V | <= 200 V |
| Pico conservador de `Vds` | 760 V | <= 800 V |
| Capacitor de saida calculado | 597 uF | `DeltaVo <= 150 mV` |
| Snubber calculado | 37,27 kohm / 3,79 nF | `Psn = 3,48 W` |
| Eficiencia considerando apenas o snubber | 93,50% | - |

## Estrutura do repositorio

```text
.
|-- main.py                    # calculos e formas de onda teoricas
|-- README.md                  # memoria do fluxo de projeto
`-- LTSpice/
    |-- TRAFOLTSPICE.asc       # circuito editavel
    |-- Draft2.raw             # resultado transiente
    |-- Draft2.op.raw          # ponto de operacao
    |-- Draft2.log             # log da simulacao
    `-- Draft2.plt             # configuracao dos graficos
```

## Referencia

Fairchild Semiconductor, **AN-4147 - Design Guidelines for RCD Snubber of Flyback Converters**, Rev. 1.1.0, 2006.

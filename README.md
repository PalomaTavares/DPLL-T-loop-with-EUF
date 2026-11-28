# TP de SMT Solving: o custo da politeness para tipos de dados algébricos

DPLL(T) próprio para EUF mais uma teoria mínima de listas (`nil`/`cons`), com dois
back-ends de combinação polida sobre a mesma infraestrutura:

- `general`: arranjos sobre todas as variáveis de elemento de wit(φ2) (Teorema 3 de Jovanović e Barrett).
- `restricted`: arranjos só sobre as variáveis compartilhadas com φ1 (Corolário 2 de Sheng et al.).

O projeto mede quanto custa a diferença entre os dois (número de arranjos, que é o número de Bell,
chamadas às teorias e tempo). Não propõe uma otimização nova.

## Setup

Python 3.12 (testado em 3.12.3, Linux).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Dependências

| Pacote | Uso | Onde |
|---|---|---|
| `python-sat` (Glucose3) | motor SAT do laço DPLL(T) | `smtsolver/dpllt.py` |
| `cvc5` | oráculo de correção e tempo de referência; **não é usado pelo solver** | `benchmarks/oracle.py`, `tests/`, `validation/` |
| `pytest` | testes | `tests/` |
| `matplotlib` | gráficos | `experiments/plot_fraction.py` |

Teorias, purificação, combinação polida e instrumentação são implementação própria.

## Arquitetura

- `smtsolver/`: o solver. Não importa `benchmarks`, `experiments`, `tests` nem `validation`, e não importa o cvc5.
- `benchmarks/`: famílias de instâncias (`families.py`), oráculo cvc5 (`oracle.py`) e números de Bell (`bell.py`).
- `experiments/`: scripts de medição, tabelas e gráficos.
- `validation/`: validações independentes contra o cvc5.
- `tests/`: suíte pytest.
- `data/`: dados brutos e gráficos gerados.
- `smt2/`: exemplo SMT-LIB.

## Como rodar

Todos os comandos partem da raiz do repositório, com o ambiente virtual ativo.

### Verificar a correção

```bash
python -m pytest -q                   # 255 testes, cerca de 1 min
python -m validation.against_cvc5
python -m validation.datatypes_cvc5
python -m validation.dpllt_random
python -m experiments.demo            # roda tudo acima e mostra uma instância nos dois modos
```

### Reproduzir os resultados

```bash
python -m experiments.analytic_table
python -m experiments.measure --out data/measurements_run5.csv
python -m experiments.bell_table --ks 1 2 3 --ns 0 1 2 3 4 --out data/bell_table.csv
python -m experiments.plot_fraction data/bell_table.csv data/fraction.png
```

| Comando | Produz | Duração aproximada |
|---|---|---|
| `analytic_table` | Bell(Vg), Bell(Vr) e razão, com o veredito do cvc5 | segundos |
| `measure` | `data/measurements_run5.csv`: arranjos, chamadas, tempo e tempo do cvc5 por configuração | 3 a 5 min |
| `bell_table` | `data/bell_table.csv`: Bell esperado contra arranjos testados, nos dois modos | 2 a 3 min |
| `plot_fraction` | `data/fraction.png`: ganho em função de \|Vr\|/\|Vg\| | segundos |

Configurações cuja estimativa passa do orçamento (`--budget`, 120 s por padrão) são puladas e
registradas no CSV com `skipped=1`. Os tempos dependem da máquina; o número de arranjos não.
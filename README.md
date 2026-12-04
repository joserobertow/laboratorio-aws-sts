# Laboratório AWS STS — Credenciais Temporárias

Projeto de aprendizado prático realizado como **atividade da Escola da Nuvem**, com foco em credenciais temporárias na AWS usando **AWS Security Token Service (STS)** e **IAM Roles**.

> Este repositório documenta minha prática de estudo. Não inclui materiais protegidos por senha, credenciais reais, nem conteúdo copiado de plataformas de terceiros.

## Objetivos

- Criar uma role IAM temporária com permissão `AmazonS3FullAccess`.
- Alternar para a role no console AWS e via CLI.
- Gerar credenciais temporárias via STS.
- Configurar e testar credenciais na AWS CLI.
- Simular expiração de credenciais.
- Compreender o impacto da **política de confiança** (trust policy) da role.
- Excluir os recursos criados ao final do laboratório.

## Conceitos praticados

| Conceito | O que foi praticado |
|---|---|
| **IAM Role** | Criação de role com política de confiança para usuário IAM |
| **AssumeRole** | Troca de identidade no console e obtenção de credenciais temporárias |
| **STS** | Geração de `AccessKeyId`, `SecretAccessKey` e `SessionToken` |
| **Least privilege / validação** | Acesso permitido ao S3 e negado a serviços sem permissão (ex.: Lambda) |
| **Expiração** | Sessão temporária expira conforme `--duration` / duração máxima |
| **Trust policy** | Alterar a entidade confiável pode impedir o `AssumeRole` |

## Arquitetura (visão geral)

Diagramas originais criados para este repositório (sem uso de material protegido de terceiros):

![Arquitetura AWS STS AssumeRole](images/arquitetura-sts-assumerole.svg)

![Ciclo de credenciais temporárias](images/ciclo-credenciais-temporarias.svg)

![Evidência aws sts get-caller-identity](images/evidencia-get-caller-identity.svg)

<details>
<summary>Versão textual (resumo)</summary>

`	ext
Usuário IAM (permissão para assumir role)
        │
        ├── Console AWS: Switch Role -> Role temporária -> acesso ao S3
        │
        └── CloudShell/CLI
              │
              ├── python3 credenciais_temporarias.py --role-arn ... --session-name ... --duration ...
              │         │
              │         └── AWS STS AssumeRole
              │                 │
              │                 └── Credenciais temporárias
              │                       ├── AccessKeyId
              │                       ├── SecretAccessKey
              │                       └── SessionToken
              │
              └── aws configure + ~/.aws/credentials (+ session token)
                        │
                        ├── aws s3 ls          -> permitido
                        ├── aws lambda list-functions -> negado (sem permissão)
                        └── após expiração     -> credenciais expiradas
`

</details>
## Pré-requisitos

- Conta AWS para laboratório (evitar conta root).
- Usuário IAM com permissões para criar/gerenciar roles, assumir roles e usar CloudShell.
- Familiaridade básica com Linux/CLI e AWS CLI.
- Python 3 e `boto3` no CloudShell (ou ambiente equivalente).

## Passo a passo (resumo da prática)

### 1) Preparar o ambiente

No AWS CloudShell:

```bash
sudo yum update -y
sudo yum install -y python3
python3 --version

pip3 install boto3 --upgrade
python3 -c "import boto3; print(boto3.__version__)"
```

### 2) Criar role IAM temporária

- IAM > **Funções/Roles** > **Criar perfil**.
- Tipo de entidade confiável: **Política de confiança personalizada**.
- Adicionar entidade principal: **Usuários IAM** e informar o ARN do seu usuário IAM.
- Adicionar permissão: **AmazonS3FullAccess**.
- Nome sugerido: `Role-<seu-nome>`.

### 3) Alternar para a role no console

- Duplicar aba do console.
- Clicar no nome da conta > **Alternar função/Switch Role**.
- Informar ID da conta, nome da role e nome de exibição.
- Validar: acesso ao **S3** deve funcionar; acesso a **Lambda** deve ser negado.

### 4) Verificar identidade

```bash
aws sts get-caller-identity
```

A resposta deve mostrar a identidade ativa (usuário ou role assumida, conforme o contexto).

### 5) Gerar credenciais temporárias com STS

Exemplo de execução do script deste repositório:

```bash
python3 scripts/credenciais_temporarias.py \
  --role-arn arn:aws:iam::SEU_ID_CONTA:role/Role-seu-nome \
  --session-name AcessoTemporario \
  --duration 3600
```

> `--duration 7200` pode falhar se a duração máxima da sessão da role estiver em 3600s (1h). Ajuste conforme a configuração da role.

### 6) Configurar credenciais na AWS CLI

```bash
aws configure
# AWS Access Key ID: <valor temporário>
# AWS Secret Access Key: <valor temporário>
# Default region name: us-east-1
# Default output format: json
```

Adicionar o session token em `~/.aws/credentials`:

```ini
aws_session_token = SEU_SESSION_TOKEN
```

### 7) Testar acessos

```bash
aws s3 ls                         # esperado: permitido
aws sts get-caller-identity        # esperado: identidade da role/sessão
aws lambda list-functions          # esperado: AccessDenied (sem permissão)
```

### 8) Simular expiração

Após o tempo definido em `--duration`, repetir:

```bash
aws s3 ls
```

Esperado: erro de credencial expirada.

### 9) Restaurar credenciais originais

Remover/comentar `aws_access_key_id`, `aws_secret_access_key`, `aws_session_token` em `~/.aws/credentials` e configurações temporárias em `~/.aws/config`, depois confirmar:

```bash
aws sts get-caller-identity
```

### 10) Testar política de confiança

Ao alterar a **Trust Policy** da role para uma entidade que não seja seu usuário/role autorizada, o `AssumeRole` deve falhar com acesso negado. Isso demonstra que a trust policy controla **quem pode assumir** a role.

## Evidência principal

A evidência central do laboratório é a saída de:

```bash
aws sts get-caller-identity
```

mostrando a identidade atual (usuário/role). Salve seu print próprio em `images/04-sts-get-caller-identity.png` se quiser publicar a evidência.

## Script incluído

- [`scripts/credenciais_temporarias.py`](scripts/credenciais_temporarias.py): script **limpo/exemplo** que chama `sts:AssumeRole` e imprime as credenciais temporárias em JSON.  
  **Não contém segredos**. Use apenas em ambiente de estudo e trate as credenciais geradas como sensíveis.

## Boas práticas de segurança

- Nunca commitar `~/.aws/credentials`, tokens, chaves ou `.env`.
- Usar menor privilégio possível (aqui, S3 full access foi apenas para o exercício).
- Preferir credenciais temporárias a chaves de longa duração.
- Revogar/excluir roles e recursos após o laboratório.
- Revisar prints antes de publicar (ocultar IDs de conta, ARNs sensíveis, tokens).

## Limpeza

- Excluir arquivos temporários do CloudShell.
- Excluir a role IAM criada para o laboratório.
- Restaurar/remover credenciais temporárias locais.

## Estrutura do repositório

```text
.
├── README.md
├── LICENSE
├── .gitignore
├── images/
│   └── README.md
└── scripts/
    └── credenciais_temporarias.py
```

## Créditos

Atividade prática realizada como parte do meu aprendizado na **Escola da Nuvem**. Este repositório é um registro pessoal de estudo, escrito com minhas próprias palavras.

---

**Data da atividade:** 01 de outubro de 2026.

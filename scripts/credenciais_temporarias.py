#!/usr/bin/env python3
"""Gera credenciais temporárias AWS STS assumindo uma role IAM.

Exemplo de uso educacional. Não inclua credenciais reais neste arquivo.
"""

from __future__ import annotations

import argparse
import json
import sys

import boto3
from botocore.exceptions import BotoCoreError, ClientError


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Assume uma role IAM e exibe credenciais temporárias do STS."
    )
    parser.add_argument(
        "--role-arn",
        required=True,
        help="ARN da role a ser assumida, ex.: arn:aws:iam::123456789012:role/MinhaRole",
    )
    parser.add_argument(
        "--session-name",
        default="AcessoTemporario",
        help="Nome da sessão STS (padrão: AcessoTemporario)",
    )
    parser.add_argument(
        "--duration",
        type=int,
        default=3600,
        help="Duração da sessão em segundos (padrão: 3600; máximo depende da role)",
    )
    parser.add_argument(
        "--region",
        default=None,
        help="Região AWS opcional para o cliente STS, ex.: us-east-1",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    if args.duration <= 0:
        print("Erro: --duration deve ser um inteiro positivo.", file=sys.stderr)
        return 2

    try:
        sts = boto3.client("sts", region_name=args.region) if args.region else boto3.client("sts")
        response = sts.assume_role(
            RoleArn=args.role_arn,
            RoleSessionName=args.session_name,
            DurationSeconds=args.duration,
        )
    except (ClientError, BotoCoreError) as exc:
        print(f"Erro ao assumir a role: {exc}", file=sys.stderr)
        return 1

    credentials = response.get("Credentials", {})
    assumed_role = response.get("AssumedRoleUser", {})

    output = {
        "AssumedRoleUser": {
            "Arn": assumed_role.get("Arn"),
            "AssumedRoleId": assumed_role.get("AssumedRoleId"),
        },
        "Credentials": {
            "AccessKeyId": credentials.get("AccessKeyId"),
            "SecretAccessKey": credentials.get("SecretAccessKey"),
            "SessionToken": credentials.get("SessionToken"),
            "Expiration": credentials.get("Expiration").isoformat()
            if credentials.get("Expiration")
            else None,
        },
    }

    print(json.dumps(output, indent=2, ensure_ascii=False))
    print(
        "\nAVISO: trate essas credenciais como temporárias e sensíveis. "
        "Não as publique em repositórios, prints ou chats.",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

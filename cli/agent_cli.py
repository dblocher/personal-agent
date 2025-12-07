#!/usr/bin/env python3
"""
Personal Assistant Agent CLI

Interactive command-line interface for the Personal Assistant Agent.
Supports both interactive chat mode and single-query mode.
"""

import click
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
import requests
import boto3
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest
import json as json_module

from config import load_config, save_config

console = Console()


@click.group()
def cli():
    """Personal Assistant Agent CLI - Interact with your Strands agent"""
    pass


@cli.command()
@click.option('--endpoint', prompt='API Gateway endpoint',
              help='The API Gateway endpoint URL')
@click.option('--region', default='us-east-1',
              help='AWS region')
def configure(endpoint, region):
    """Configure CLI settings"""
    save_config({
        'endpoint': endpoint,
        'region': region
    })
    console.print("[green]Configuration saved![/green]")
    console.print(f"\n[cyan]Endpoint:[/cyan] {endpoint}")
    console.print(f"[cyan]Region:[/cyan] {region}")
    console.print(f"\n[yellow]Note:[/yellow] Make sure you're logged in to AWS SSO:")
    console.print("[dim]aws sso login --profile your-profile[/dim]")


@cli.command()
@click.argument('message', required=False)
def chat(message):
    """Start interactive chat or send a single message"""
    config = load_config()

    if not config:
        console.print("[red]Please run 'agent-cli configure' first[/red]")
        console.print("\n[dim]Example:[/dim]")
        console.print("[dim]python agent_cli.py configure[/dim]")
        return

    if message:
        # Single message mode
        send_message(message, config)
    else:
        # Interactive mode
        console.print(Panel.fit(
            "[bold cyan]Personal Assistant Agent[/bold cyan]\n"
            "Type 'exit' or 'quit' to end the session",
            border_style="cyan"
        ))

        while True:
            user_input = console.input("\n[bold green]You:[/bold green] ")

            if user_input.lower() in ['exit', 'quit', 'q']:
                console.print("[yellow]Goodbye![/yellow]")
                break

            if not user_input.strip():
                continue

            send_message(user_input, config)


def format_agent_response(raw_response):
    """Format agent response to separate reasoning from user-facing message"""
    import re
    from rich.panel import Panel
    from rich.syntax import Syntax

    # Split response into paragraphs
    paragraphs = raw_response.split('\n\n')

    reasoning_parts = []
    message_parts = []

    for para in paragraphs:
        para_stripped = para.strip()

        # Identify reasoning patterns
        is_reasoning = any([
            para_stripped.startswith('The event was successfully'),
            para_stripped.startswith('Now I\'ll'),
            para_stripped.startswith('I\'ll'),
            para_stripped.startswith('Let me'),
            para_stripped.startswith('First'),
            'tool call' in para_stripped.lower(),
            'reasoning' in para_stripped.lower(),
            para_stripped.endswith('with the user.'),
            para_stripped.endswith('for the user.'),
            # Tool call patterns
            re.match(r'^\s*\[.*\]', para_stripped) and 'action' in para_stripped.lower(),
        ])

        if is_reasoning:
            reasoning_parts.append(para_stripped)
        else:
            message_parts.append(para_stripped)

    # Format output
    output_sections = []

    # Show reasoning if present (in a muted panel)
    if reasoning_parts:
        reasoning_text = '\n\n'.join(reasoning_parts)
        output_sections.append(
            Panel(
                reasoning_text,
                title="[dim]🤔 Agent Reasoning[/dim]",
                border_style="dim",
                padding=(0, 1)
            )
        )

    # Show main message
    if message_parts:
        message_text = '\n\n'.join(message_parts)
        return output_sections, message_text
    else:
        # If no clear message, return everything as message
        return output_sections, raw_response


def send_message(message, config):
    """Send message to agent and display response"""
    endpoint = config['endpoint']
    region = config.get('region', 'us-east-1')

    try:
        with console.status("[bold cyan]Agent is thinking...[/bold cyan]"):
            # Create the request
            request_body = json_module.dumps({'message': message})
            request = AWSRequest(
                method='POST',
                url=endpoint,
                data=request_body,
                headers={'Content-Type': 'application/json'}
            )

            # Sign with SigV4 using current AWS credentials (from SSO)
            session = boto3.Session()
            credentials = session.get_credentials()

            if not credentials:
                console.print("[red]Error: No AWS credentials found.[/red]")
                console.print("[yellow]Please login to AWS SSO:[/yellow]")
                console.print("[dim]aws sso login --profile your-profile[/dim]")
                return

            SigV4Auth(credentials, 'execute-api', region).add_auth(request)

            # Send the signed request
            response = requests.post(
                endpoint,
                data=request_body,
                headers=dict(request.headers),
                timeout=300  # 5 minute timeout for complex reasoning
            )

        if response.status_code == 200:
            agent_response = response.json().get('response', '')

            # Format response to separate reasoning from message
            reasoning_sections, main_message = format_agent_response(agent_response)

            # Print reasoning sections first (if any)
            if reasoning_sections:
                console.print()  # Blank line
                for section in reasoning_sections:
                    console.print(section)

            # Print main message
            console.print("\n[bold blue]Assistant:[/bold blue]")
            console.print(Markdown(main_message))
        elif response.status_code == 403:
            console.print(f"[red]Error: Access Denied (403)[/red]")
            console.print("[yellow]This usually means:[/yellow]")
            console.print("1. Your AWS SSO session has expired")
            console.print("2. You don't have permission to invoke this API")
            console.print("\n[dim]Try running:[/dim]")
            console.print("[dim]aws sso login --profile your-profile[/dim]")
        else:
            console.print(f"[red]Error: {response.status_code}[/red]")
            try:
                error_body = response.json()
                console.print(f"[red]{json_module.dumps(error_body, indent=2)}[/red]")
            except:
                console.print(f"[red]{response.text}[/red]")

    except requests.exceptions.Timeout:
        console.print("[red]Request timed out. The agent may be processing a complex query.[/red]")
    except requests.exceptions.ConnectionError:
        console.print("[red]Connection error. Please check your endpoint URL.[/red]")
        console.print(f"[dim]Current endpoint: {endpoint}[/dim]")
    except Exception as e:
        console.print(f"[red]Error: {str(e)}[/red]")


@cli.command()
def test():
    """Test connection to the agent"""
    config = load_config()

    if not config:
        console.print("[red]Please run 'agent-cli configure' first[/red]")
        return

    console.print("[cyan]Testing connection to agent...[/cyan]")
    console.print(f"[dim]Endpoint: {config['endpoint']}[/dim]\n")

    send_message("Hello! Can you confirm you're working?", config)


@cli.command()
def info():
    """Show current configuration"""
    config = load_config()

    if not config:
        console.print("[yellow]No configuration found.[/yellow]")
        console.print("\n[dim]Run:[/dim]")
        console.print("[dim]python agent_cli.py configure[/dim]")
        return

    console.print(Panel.fit(
        f"[bold cyan]Current Configuration[/bold cyan]\n\n"
        f"[green]Endpoint:[/green] {config.get('endpoint', 'Not set')}\n"
        f"[green]Region:[/green] {config.get('region', 'Not set')}",
        border_style="cyan"
    ))

    # Check AWS credentials
    try:
        session = boto3.Session()
        credentials = session.get_credentials()
        if credentials:
            # Get caller identity
            sts = boto3.client('sts')
            identity = sts.get_caller_identity()
            console.print(f"\n[green]✓[/green] AWS Credentials Active")
            console.print(f"[dim]Account: {identity['Account']}[/dim]")
            console.print(f"[dim]User/Role: {identity['Arn']}[/dim]")
        else:
            console.print(f"\n[red]✗[/red] No AWS credentials found")
    except Exception as e:
        console.print(f"\n[red]✗[/red] AWS credential check failed: {str(e)}")


if __name__ == '__main__':
    cli()

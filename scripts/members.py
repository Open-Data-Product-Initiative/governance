"""Load and validate the public membership registry without granting authority."""
import json
from pathlib import Path
import yaml
from jsonschema import Draft202012Validator, FormatChecker


def load_members(root):
    root = Path(root)
    from validate_governance import UniqueLoader
    registry = yaml.load((root/'tsc/members.yaml').read_text(), Loader=UniqueLoader)
    schema = json.loads((root/'schemas/members.schema.json').read_text())
    issues = [f'membership {list(e.absolute_path)}: {e.message}' for e in Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(registry)]
    if issues:
        return registry, issues
    seen = set()
    for member in registry['members']:
        ident = member['id']
        if ident in seen: issues.append(f'duplicate member id: {ident}')
        seen.add(ident)
        if member['appointmentDate'] and member['termExpiration'] and member['termExpiration'] < member['appointmentDate']:
            issues.append(f'{ident}: term expiration precedes appointment')
        decision = member['appointmentDecision']
        if decision:
            path = root/'decisions'/f'{decision}.md'
            if not path.exists():
                issues.append(f'{ident}: appointment decision {decision} does not exist')
            else:
                from validate_governance import parse
                metadata, body = parse(path.read_text())
                if metadata.get('outcome') != 'accepted' or member['name'] not in body:
                    issues.append(f'{ident}: appointment decision must be accepted and name the member')
    return registry, issues

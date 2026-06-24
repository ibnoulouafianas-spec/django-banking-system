import os
import django
from django.apps import apps
from django.db.models import ForeignKey, OneToOneField, ManyToManyField

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'banking_project.settings')
django.setup()

puml_lines = ["@startuml", "left to right direction", "skinparam roundcorner 5", "skinparam class {", "  BackgroundColor white", "  ArrowColor black", "  BorderColor black", "}"]

local_apps = ['accounts', 'bank_accounts', 'branches', 'cards', 'core', 'credits', 'customers', 'employees', 'transactions']
models = []
for app_label in local_apps:
    try:
        app_config = apps.get_app_config(app_label)
        for model in app_config.get_models():
            models.append(model)
    except Exception as e:
        print(f"Error loading {app_label}: {e}")

for model in models:
    model_name = model.__name__
    puml_lines.append(f'class {model_name} {{')
    
    for field in model._meta.fields:
        if not field.is_relation:
            field_type = field.__class__.__name__
            puml_lines.append(f'  {field.name}: {field_type}')
    
    puml_lines.append('}')

    for field in model._meta.fields:
        if field.is_relation:
            related_model = field.related_model.__name__ if field.related_model else None
            if related_model and field.related_model in models:
                if isinstance(field, OneToOneField):
                    puml_lines.append(f'{model_name} "1" -- "1" {related_model} : {field.name}')
                elif isinstance(field, ForeignKey):
                    puml_lines.append(f'{model_name} "*" -- "1" {related_model} : {field.name}')

    for field in model._meta.many_to_many:
        related_model = field.related_model.__name__ if field.related_model else None
        if related_model and field.related_model in models:
            puml_lines.append(f'{model_name} "*" -- "*" {related_model} : {field.name}')

puml_lines.append("@enduml")

with open('diagram.puml', 'w', encoding='utf-8') as f:
    f.write('\n'.join(puml_lines))
print("Done!")

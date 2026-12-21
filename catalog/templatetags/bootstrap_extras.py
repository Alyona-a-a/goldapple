from django import template

register = template.Library()


@register.filter
def bs(field):
    widget = field.field.widget
    if widget.input_type == "checkbox":
        css = "form-check-input"
    elif widget.input_type == "select":
        css = "form-select"
    else:
        css = "form-control"
    if field.errors:
        css += " is-invalid"
    return field.as_widget(attrs={"class": css})

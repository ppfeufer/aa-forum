"""
Template test helpers.
"""

# Django
from django.template import Context, Template


def render_template(string: str, context=None) -> str:
    """
    Render a Django template string with the given context.

    :param string: The template string to render.
    :param context: The context dictionary to use for rendering the template.
    :return: The rendered template as a string.
    """

    context = context or {}
    context = Context(dict_=context)

    return Template(template_string=string).render(context=context)

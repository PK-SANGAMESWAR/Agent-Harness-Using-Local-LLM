"""Neutral template helpers: templates ask a question, the answer may depend on the profile."""

from django import template

from qa_hooks.bugs import bug_on

register = template.Library()


@register.simple_tag
def can_manage_comment(user, comment) -> bool:
    return bool(user.is_authenticated and (user == comment.author or bug_on("c08")))

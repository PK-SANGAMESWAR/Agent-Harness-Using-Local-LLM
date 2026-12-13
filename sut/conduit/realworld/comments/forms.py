from __future__ import annotations

from django import forms
from qa_hooks.bugs import bug_on

from .models import Comment


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ["content"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not bug_on("c10"):
            self.fields["content"].widget.attrs["aria-label"] = "Comment"

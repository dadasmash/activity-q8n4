from django.db import models


class ActivitySession(models.Model):
    token = models.CharField(max_length=64, unique=True)
    staff = models.BooleanField(default=False)
    status = models.CharField(max_length=16, default="intro")
    page_index = models.IntegerField(default=0)
    page_started_at = models.DateTimeField(null=True, blank=True)
    completion_code = models.CharField(max_length=39, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.token


class ActivityAnswer(models.Model):
    session = models.ForeignKey(ActivitySession, on_delete=models.CASCADE, related_name="answers")
    page_key = models.CharField(max_length=40)
    answers = models.JSONField(default=dict)
    timing_ms = models.PositiveIntegerField(default=0)
    instruction_ok = models.JSONField(null=True, blank=True)

    class Meta:
        unique_together = ("session", "page_key")

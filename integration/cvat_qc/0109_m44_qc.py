from django.conf import settings
from django.db import migrations,models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies=[('engine','0108_m44_review'),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[migrations.CreateModel(name='M44QCRun',fields=[
        ('id',models.AutoField(primary_key=True,serialize=False,auto_created=True,verbose_name='ID')),
        ('created_date',models.DateTimeField(auto_now_add=True)),('updated_date',models.DateTimeField(auto_now=True)),
        ('result_id',models.CharField(max_length=64)),('source_annotation_version',models.CharField(max_length=64)),
        ('checker_version',models.CharField(max_length=80)),('payload',models.JSONField()),('rows',models.JSONField()),
        ('task',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to='engine.task',related_name='m44_qc_runs')),
        ('created_by',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to=settings.AUTH_USER_MODEL,related_name='+')),
    ],options={'constraints':[models.UniqueConstraint(fields=('task','result_id'),name='m44_qc_run_unique')]})]

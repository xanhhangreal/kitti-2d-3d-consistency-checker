from django.conf import settings
from django.db import migrations,models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies=[('engine','0109_m44_qc'),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[migrations.CreateModel(name='M44QCReview',fields=[
        ('id',models.AutoField(primary_key=True,serialize=False,auto_created=True,verbose_name='ID')),
        ('created_date',models.DateTimeField(auto_now_add=True)),('updated_date',models.DateTimeField(auto_now=True)),
        ('sample_id',models.CharField(max_length=120)),('verdict',models.CharField(max_length=24)),
        ('reason',models.TextField()),('confidence',models.FloatField()),
        ('run',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to='engine.m44qcrun',related_name='reviews')),
        ('reviewer',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to=settings.AUTH_USER_MODEL,related_name='+')),
    ],options={'constraints':[models.UniqueConstraint(fields=('run','reviewer','sample_id'),name='m44_qc_review_unique')]})]

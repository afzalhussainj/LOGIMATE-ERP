from django.contrib import admin

from apps.air_export.models import (
    AirExportCommissionRecord,
    AirExportCommissionRule,
    AirExportDocumentLog,
    AirExportHAWB,
    AirExportMAWB,
    AirExportStatusHistory,
)

admin.site.register(AirExportMAWB)
admin.site.register(AirExportHAWB)
admin.site.register(AirExportStatusHistory)
admin.site.register(AirExportDocumentLog)
admin.site.register(AirExportCommissionRule)
admin.site.register(AirExportCommissionRecord)

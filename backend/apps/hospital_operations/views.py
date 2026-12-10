
from rest_framework import generics

from .models import HospitalOperationsAnalysis
from .serializers import HospitalOperationsAnalysisSerializer


class HospitalOperationsAnalysisListCreateView(generics.ListCreateAPIView):

    queryset = HospitalOperationsAnalysis.objects.all()
    serializer_class = HospitalOperationsAnalysisSerializer

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView, DetailView, ListView, TemplateView, UpdateView, View

from core.mixins import EmployeeRequiredMixin
from .forms import CreditAnalysisForm, CreditApplicationForm, RiskAssessmentForm
from .models import CreditAnalysis, CreditApplication, CreditProduct, RiskAssessment


class CreditApplicationListView(LoginRequiredMixin, ListView):
    model = CreditApplication
    template_name = 'credits/list.html'
    context_object_name = 'applications'
    paginate_by = 20

    def get_queryset(self):
        qs = CreditApplication.objects.select_related(
            'customer', 'product', 'decided_by'
        ).order_by('-submitted_at')
        if self.request.user.role == 'customer':
            qs = qs.filter(customer__user=self.request.user)
        status = self.request.GET.get('status')
        if status:
            qs = qs.filter(status=status)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['status'] = self.request.GET.get('status', '')
        return ctx


class CreditApplicationCreateView(LoginRequiredMixin, CreateView):
    model = CreditApplication
    form_class = CreditApplicationForm
    template_name = 'credits/form.html'
    success_url = reverse_lazy('credits:list')

    def dispatch(self, request, *args, **kwargs):
        if request.user.role == 'customer' and not hasattr(request.user, 'customer_profile'):
            messages.error(request, "Aucun profil client lié à votre compte.")
            return redirect('dashboard:index')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        if self.request.user.role == 'customer':
            form.instance.customer = self.request.user.customer_profile
        else:
            customer_id = self.request.POST.get('customer_id')
            if not customer_id:
                messages.error(self.request, "Veuillez sélectionner un client.")
                return self.form_invalid(form)
            from customers.models import Customer
            form.instance.customer = get_object_or_404(Customer, pk=customer_id)
        form.instance.status = CreditApplication.Status.SUBMITTED
        messages.success(self.request, "Demande de crédit soumise avec succès.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        if self.request.user.role != 'customer':
            from customers.models import Customer
            ctx['customers'] = Customer.objects.filter(is_active=True).order_by('full_name')
        return ctx


class CreditApplicationDetailView(LoginRequiredMixin, DetailView):
    model = CreditApplication
    template_name = 'credits/detail.html'
    context_object_name = 'application'

    def get_queryset(self):
        qs = super().get_queryset().select_related(
            'customer', 'product', 'decided_by', 'analysis', 'risk_assessment'
        )
        if self.request.user.role == 'customer':
            qs = qs.filter(customer__user=self.request.user)
        return qs


class AnalyzeCreditView(EmployeeRequiredMixin, View):
    template_name = 'credits/analyze.html'

    def _get_or_init(self, app):
        analysis, created = CreditAnalysis.objects.get_or_create(application=app)
        if created or analysis.credit_score == 0:
            analysis.compute()
            analysis.save()
        return analysis

    def get(self, request, pk):
        app = get_object_or_404(CreditApplication, pk=pk)
        analysis = self._get_or_init(app)
        form = CreditAnalysisForm(instance=analysis)
        return render(request, self.template_name, {
            'application': app, 'analysis': analysis, 'form': form,
        })

    def post(self, request, pk):
        app = get_object_or_404(CreditApplication, pk=pk)
        analysis = self._get_or_init(app)
        if request.POST.get('action') == 'recompute':
            analysis.compute()
            analysis.analyzed_by = request.user
            analysis.save()
            messages.success(request, "Score recalculé.")
            return redirect('credits:analyze', pk=pk)
        form = CreditAnalysisForm(request.POST, instance=analysis)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.analyzed_by = request.user
            obj.save()
            if app.status in (CreditApplication.Status.SUBMITTED, CreditApplication.Status.UNDER_REVIEW):
                app.status = CreditApplication.Status.ANALYZED
                app.save(update_fields=['status'])
            messages.success(request, "Analyse enregistrée.")
            return redirect('credits:detail', pk=pk)
        return render(request, self.template_name, {
            'application': app, 'analysis': analysis, 'form': form,
        })


class RiskAssessmentView(LoginRequiredMixin, View):
    template_name = 'credits/risk.html'

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.is_chef_agence:
            messages.error(request, "Accès réservé au chef d'agence.")
            return redirect('credits:list')
        return super().dispatch(request, *args, **kwargs)

    def _get_or_init(self, app):
        ra, _ = RiskAssessment.objects.get_or_create(
            application=app,
            defaults={'exposure_amount': app.amount_requested},
        )
        return ra

    def get(self, request, pk):
        app = get_object_or_404(CreditApplication, pk=pk)
        ra = self._get_or_init(app)
        form = RiskAssessmentForm(instance=ra)
        return render(request, self.template_name, {
            'application': app, 'assessment': ra, 'form': form,
        })

    def post(self, request, pk):
        app = get_object_or_404(CreditApplication, pk=pk)
        ra = self._get_or_init(app)
        form = RiskAssessmentForm(request.POST, instance=ra)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.assessed_by = request.user
            obj.save()
            if obj.decision == RiskAssessment.Decision.APPROVE:
                app.status = CreditApplication.Status.APPROVED
                app.decided_by = request.user
                app.decided_at = timezone.now()
                app.save(update_fields=['status', 'decided_by', 'decided_at'])
                messages.success(request, "Crédit approuvé.")
            elif obj.decision == RiskAssessment.Decision.REJECT:
                app.status = CreditApplication.Status.REJECTED
                app.decided_by = request.user
                app.decided_at = timezone.now()
                app.rejection_reason = obj.notes
                app.save(update_fields=['status', 'decided_by', 'decided_at', 'rejection_reason'])
                messages.warning(request, "Crédit rejeté.")
            else:
                messages.info(request, "Décision escaladée.")
            return redirect('credits:detail', pk=pk)
        return render(request, self.template_name, {
            'application': app, 'assessment': ra, 'form': form,
        })


class CreditProductListView(EmployeeRequiredMixin, ListView):
    model = CreditProduct
    template_name = 'credits/products.html'
    context_object_name = 'products'


class StartReviewView(EmployeeRequiredMixin, View):
    def post(self, request, pk):
        app = get_object_or_404(CreditApplication, pk=pk)
        if app.status == CreditApplication.Status.SUBMITTED:
            app.status = CreditApplication.Status.UNDER_REVIEW
            app.save(update_fields=['status'])
            messages.success(request, "Demande mise en analyse.")
        return redirect('credits:detail', pk=pk)


class DisburseCreditView(EmployeeRequiredMixin, View):
    def post(self, request, pk):
        app = get_object_or_404(CreditApplication, pk=pk)
        if app.status != CreditApplication.Status.APPROVED:
            messages.error(request, "Seules les demandes approuvées peuvent être débloquées.")
            return redirect('credits:detail', pk=pk)
        # Credit the customer's first active account if any
        target_account = app.customer.bank_accounts.filter(status='active').first()
        if not target_account:
            messages.error(request, "Aucun compte actif pour ce client.")
            return redirect('credits:detail', pk=pk)
        try:
            from decimal import Decimal
            from transactions.models import Transaction
            from core.utils import generate_transaction_id
            tx = Transaction.objects.create(
                transaction_id=generate_transaction_id(),
                transaction_type='deposit',
                destination_account=target_account,
                amount=app.amount_requested,
                status='pending',
                description=f"Déblocage crédit {app.reference}",
                processed_by=request.user,
            )
            tx.process()
            app.status = CreditApplication.Status.DISBURSED
            app.save(update_fields=['status'])
            messages.success(request, f"Crédit débloqué sur le compte {target_account.account_number}.")
        except Exception as e:
            messages.error(request, f"Échec du déblocage: {e}")
        return redirect('credits:detail', pk=pk)


class RiskDashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'credits/risk_dashboard.html'

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.is_chef_agence:
            messages.error(request, "Accès réservé au chef d'agence ou administrateur.")
            return redirect('dashboard:index')
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        from decimal import Decimal
        from django.db.models import Avg, Count, Sum
        ctx = super().get_context_data(**kwargs)
        ctx['pending'] = CreditApplication.objects.filter(
            status__in=[CreditApplication.Status.SUBMITTED, CreditApplication.Status.UNDER_REVIEW, CreditApplication.Status.ANALYZED]
        ).select_related('customer', 'product', 'analysis').order_by('-submitted_at')[:30]
        ctx['high_risk_count'] = CreditAnalysis.objects.filter(risk_level__in=['high', 'critical']).count()
        ctx['avg_score'] = CreditAnalysis.objects.aggregate(s=Avg('credit_score'))['s'] or 0
        ctx['total_exposure'] = RiskAssessment.objects.aggregate(s=Sum('exposure_amount'))['s'] or Decimal('0.00')
        ctx['by_level'] = CreditAnalysis.objects.values('risk_level').annotate(c=Count('id')).order_by('risk_level')
        return ctx

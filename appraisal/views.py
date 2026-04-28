import logging
from django.shortcuts import render, redirect
from django.views import View
from myRequest.views import UserObjectMixins
from asgiref.sync import sync_to_async
from django.core.cache import cache
import aiohttp
from datetime import datetime
from django.contrib import messages
from django.conf import settings as config


class EmployeeTargets(UserObjectMixins, View):
    template_name = "targets.html"
    logger = logging.getLogger("appraisal")

    def get(self, request):
        try:
            full_Name = request.session["full_name"]
            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")
            dpt = request.session["User_Responsibility_Center"]
            employeeNo = request.session["Employee_No_"]
            ctx = {}
            objectives = []
            appraisal_period = None
            departmental_appraisal_period = None

            dpt = dpt[0]

            if "&" in dpt:
                dpt = dpt.replace("&", "%26")
            QyAppraisalPeriods = config.O_DATA.format(
                "/QyAppraisalPeriods?$filter=Current%20eq%20true"
            )
            PeriodsResponse = self.get_object(QyAppraisalPeriods)

            task_get_periods = [x for x in PeriodsResponse["value"]]

            for period in task_get_periods:
                appraisal_period = period["Code"]
                request.session["appraisal_period"] = appraisal_period

            QyDepartmentalAppraisalPeriods = config.O_DATA.format(
                f"/QyDepartmentalAppraisalPeriods?$filter=FinancialYear%20eq%20%27{appraisal_period}%27%20and%20Department%20eq%20%27{dpt[0]}%27"
            )
            DepartmentalAppraisalPeriodsResponse = self.get_object(
                QyDepartmentalAppraisalPeriods
            )

            for period in DepartmentalAppraisalPeriodsResponse["value"]:
                departmental_appraisal_period = period["Code"]
                request.session["departmental_appraisal_period"] = (
                    departmental_appraisal_period
                )

            QyAppraisalDivisionalObjectives = config.O_DATA.format(
                f"/QyAppraisalDivisionalObjectives?$filter=PeriodCode%20eq%20%27{departmental_appraisal_period}%27%20and%20GlobalDimension2Code%20eq%20%27{dpt[0]}%27"
            )
            DivisionalObjectivesResponse = self.get_object(
                QyAppraisalDivisionalObjectives
            )

            objectives = [x for x in DivisionalObjectivesResponse["value"]]

            QyDepartmentalAppraisalTargets = config.O_DATA.format(
                f"/QyDepartmentalAppraisalTargets?$filter=EmployeeNo%20eq%20%27{employeeNo}%27"
            )
            AppraisalTargetsResponse = self.get_object(QyDepartmentalAppraisalTargets)
            Targets = [x for x in AppraisalTargetsResponse["value"]]
            ctx = {
                "objectives": objectives,
                "full": full_Name,
                "encoded_string": encoded_string,
                "image_format": image_format,
                "Targets": Targets,
            }
        except Exception as e:
            print(e)
            self.logger.error(f"{e}")
            messages.error(request, f"{e}")
            return redirect("dashboard")
        return render(request, self.template_name, ctx)

    def post(self, request):
        try:
            soap_headers = request.session["soap_headers"]
            myUserID = request.session["User_ID"]
            myAction = request.POST.get("myAction")
            targetCode = request.POST.get("targetCode")
            employeeNo = request.session["Employee_No_"]
            divisionalAppraisalPeriod = request.session["departmental_appraisal_period"]
            divisionalObjectiveCode = request.POST.get("divisionalObjectiveCode")
            targetDescription = request.POST.get("targetDescription")
            performanceIndicators = request.POST.get("performanceIndicators")

            response = self.make_appraisal_soap_request(
                soap_headers,
                "FnSetEmployeeTarget",
                myUserID,
                myAction,
                targetCode,
                employeeNo,
                divisionalAppraisalPeriod,
                divisionalObjectiveCode,
                targetDescription,
                performanceIndicators,
            )
            if response != "" and response != None and response != "0":
                messages.success(request, f"{response} added successfully")
                return redirect("EmployeeTargets")
            messages.error(request, f"{response}")
            self.logger.error(f"{response}")
            return redirect("EmployeeTargets")
        except Exception as e:
            self.logger.error(f"{e}")
            messages.error(request, f"{e}")
            return redirect("EmployeeTargets")


class Appraisals(UserObjectMixins, View):
    template_name = "appraisals.html"
    logger = logging.getLogger("appraisal")

    def get(self, request):
        try:
            full_Name = request.session["full_name"]
            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")
            dpt = request.session["User_Responsibility_Center"]
            employeeNo = request.session["Employee_No_"]
            appraisal_requests = []

            QyEmployeeAppraisals = config.O_DATA.format(
                f"/QyEmployeeAppraisals?$filter=EmployeeNo%20eq%20%27{employeeNo}%27"
            )

            AppraisalsResponse = self.get_object(QyEmployeeAppraisals)

            task_get_open_appraisals = [
                x
                for x in AppraisalsResponse["value"]
                if x["Status"] == "Open" or x["Status"] == "Self Appraisal"
            ]

            appraisal_requests = [
                x
                for x in AppraisalsResponse["value"]
                if x["Status"] == "Immediate Supervisor Appraisal"
                and x["AppraiserNo"] == employeeNo
                or x["Status"] == "2nd Supervisor Appraisal"
                and x["Supervisor2No"] == employeeNo
            ]

            ctx = {
                "full": full_Name,
                "encoded_string": encoded_string,
                "image_format": image_format,
                "task_get_open_appraisals": task_get_open_appraisals,
                "appraisal_requests": appraisal_requests,
            }
        except Exception as e:
            print(e)
            self.logger.error(f"{e}")
            messages.error(request, f"{e}")
            return redirect("dashboard")
        return render(request, self.template_name, ctx)


class AppraisalDetails(UserObjectMixins, View):
    template_name = "appraisal_details.html"
    logger = logging.getLogger("appraisal")

    def get(self, request, pk):
        try:
            full_Name = request.session["full_name"]
            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")
            dpt = request.session["User_Responsibility_Center"]
            employeeNo = request.session["Employee_No_"]
            task_get_appraisals = {}

            appraisal_period = None
            departmental_appraisal_period = None
            is_appraiser = False
            is_appraiser2 = False

            QyAppraisalPeriods = config.O_DATA.format(
                "/QyAppraisalPeriods?$filter=Current%20eq%20true"
            )
            PeriodsResponse = self.get_object(QyAppraisalPeriods)

            task_get_periods = [x for x in PeriodsResponse["value"]]

            for period in task_get_periods:
                appraisal_period = period["Code"]
                request.session["appraisal_period"] = appraisal_period

            QyEmployeeAppraisals = config.O_DATA.format(
                f"/QyEmployeeAppraisals?$filter=Code%20eq%20%27{pk}%27%20and%20EmployeeNo%20eq%20%27{employeeNo}%27"
            )

            QyDepartmentalAppraisalPeriods = config.O_DATA.format(
                f"/QyDepartmentalAppraisalPeriods?$filter=FinancialYear%20eq%20%27{appraisal_period}%27%20and%20Department%20eq%20%27{dpt[0]}%27"
            )

            DepartmentalAppraisalPeriodsResponse = self.get_object(
                QyDepartmentalAppraisalPeriods
            )

            for period in DepartmentalAppraisalPeriodsResponse["value"]:
                departmental_appraisal_period = period["Code"]
                request.session["departmental_appraisal_period"] = (
                    departmental_appraisal_period
                )

            AppraisalsResponse = self.get_object(QyEmployeeAppraisals)

            for appraisal in AppraisalsResponse["value"]:
                task_get_appraisals = appraisal
                AppraiserNo = appraisal["AppraiserNo"]
                if AppraiserNo == employeeNo:
                    is_appraiser = True
                Supervisor2No = appraisal["Supervisor2No"]
                if Supervisor2No == employeeNo:
                    is_appraiser2 = True

            QyDepartmentalAppraisalTargets = config.O_DATA.format(
                f"/QyEmployeeAppraisalScores?$filter=EmployeeNo%20eq%20%27{employeeNo}%27%20and%20DepartmentalAppraisalPeriod%20eq%20%27{departmental_appraisal_period}%27"
            )
            DepartmentalAppraisalTargetsResponse = self.get_object(
                QyDepartmentalAppraisalTargets
            )

            targets = [
                x
                for x in DepartmentalAppraisalTargetsResponse["value"]
                if x["Category"] == "Target"
            ]

            QyAppraisalTrainingRecommendations = config.O_DATA.format(
                f"/QyAppraisalTrainingRecommendations?$filter=AppraisalNo%20eq%20%27{pk}%27"
            )

            TrainingRecommendationsResponse = self.get_object(
                QyAppraisalTrainingRecommendations
            )

            trainings = [x for x in TrainingRecommendationsResponse["value"]]

            ctx = {
                "full": full_Name,
                "encoded_string": encoded_string,
                "image_format": image_format,
                "task_get_appraisals": task_get_appraisals,
                "targets": targets,
                "is_appraiser": is_appraiser,
                "trainings": trainings,
                "is_appraiser": is_appraiser,
                "is_appraiser2": is_appraiser2,
            }
        except Exception as e:
            print(e)
            self.logger.error(f"{e}")
            messages.error(request, f"{e}")
            return redirect("dashboard")
        return render(request, self.template_name, ctx)


class FnInitiateEmployeeAppraisal(UserObjectMixins, View):
    logger = logging.getLogger("appraisal")

    def post(self, request, pk):
        try:
            employeeNo = request.session["Employee_No_"]
            soap_headers = request.session["soap_headers"]

            response = self.make_appraisal_soap_request(
                soap_headers, "FnInitiateEmployeeAppraisal", pk, employeeNo
            )

            if response == True:
                messages.success(request, f"Appraisal initiated successfully")
                return redirect("AppraisalDetails", pk=pk)
            messages.error(request, f"{response}")
            self.logger.error(f"{response}")
            return redirect("Appraisals")

        except Exception as e:
            print(e)
            self.logger.error(f"{e}")
            messages.error(request, f"{e}")
            return redirect("Appraisals")


class FnAppraisalScores(UserObjectMixins, View):
    logger = logging.getLogger("appraisal")

    def post(self, request, pk):
        try:
            soap_headers = request.session["soap_headers"]
            myUserID = request.session["User_ID"]
            myAction = request.POST.get("myAction")
            employeeNo = request.session["Employee_No_"]
            score = float(request.POST.get("score"))
            comments = request.POST.get("comments")
            isisSelfAppraisal = eval(request.POST.get("isisSelfAppraisal"))
            appraisal_id = request.POST.get("appraisal_id")

            response = self.make_appraisal_soap_request(
                soap_headers,
                "FnAppraisalScores",
                myUserID,
                myAction,
                pk,
                employeeNo,
                score,
                comments,
                isisSelfAppraisal,
            )
            if response == True:
                messages.success(request, "Added successfully")
                return redirect("AppraisalDetails", pk=appraisal_id)
            messages.error(request, f"{response}")
            return redirect("AppraisalDetails", pk=appraisal_id)
        except Exception as e:
            print(e)
            self.logger.error(f"{e}")
            messages.error(request, f"{e}")
            return redirect("AppraisalDetails", pk=appraisal_id)


class FnSubmitAppraisal(UserObjectMixins, View):
    logger = logging.getLogger("appraisal")

    def post(self, request, pk):
        try:
            soap_headers = request.session["soap_headers"]
            myUserID = request.session["User_ID"]
            employeeNo = request.session["Employee_No_"]

            response = self.make_appraisal_soap_request(
                soap_headers, "FnSubmitAppraisal", myUserID, pk, employeeNo
            )
            if response == True:
                messages.success(request, "Submitted Successfully")
                return redirect("Appraisals")
            messages.error(request, f"{response}")
            return redirect("AppraisalDetails", pk=pk)
        except Exception as e:
            print(e)
            self.logger.error(f"{e}")
            messages.error(request, f"{e}")
            return redirect("AppraisalDetails", pk=pk)


class FnRecommendedTrainings(UserObjectMixins, View):
    logger = logging.getLogger("appraisal")

    def post(self, request, pk):
        try:
            soap_headers = request.session["soap_headers"]
            myUserID = request.session["User_ID"]
            myAction = request.POST.get("myAction")
            lineNo = int(request.POST.get("lineNo"))
            recommendedTraining = request.POST.get("recommendedTraining")
            isAppraiseeRecommendation = eval(
                request.POST.get("isAppraiseeRecommendation")
            )
            trainingDate = datetime.strptime(
                request.POST.get("trainingDate"), "%Y-%m-%d"
            ).date()
            trainingDuration = request.POST.get("trainingDuration")

            response = self.make_appraisal_soap_request(
                soap_headers,
                "FnRecommendedTrainings",
                myUserID,
                myAction,
                pk,
                lineNo,
                recommendedTraining,
                isAppraiseeRecommendation,
                trainingDate,
                trainingDuration,
            )

            if response == True:
                messages.success(request, "Saved Successfully")
                return redirect("AppraisalDetails", pk=pk)
            messages.error(request, f"{response}")
            return redirect("AppraisalDetails", pk=pk)
        except Exception as e:
            print(e)
            self.logger.error(f"{e}")
            messages.error(request, f"{e}")
            return redirect("AppraisalDetails", pk=pk)


class FnAppraiseeComments(UserObjectMixins, View):
    logger = logging.getLogger("appraisal")

    def post(self, request, pk):
        try:
            soap_headers = request.session["soap_headers"]
            myUserID = request.session["User_ID"]
            myAction = request.POST.get("myAction")
            employeeNo = request.session["Employee_No_"]
            isRelatedDiscusions = 1
            isDiscussionsHelpful = 1
            finalComments = request.POST.get("finalComments")
            commentsToSupervisor = request.POST.get("commentsToSupervisor")
            isMidYear = False

            response = self.make_appraisal_soap_request(
                soap_headers,
                "FnAppraiseeComments",
                myUserID,
                myAction,
                pk,
                employeeNo,
                isRelatedDiscusions,
                isDiscussionsHelpful,
                finalComments,
                commentsToSupervisor,
                isMidYear,
            )
            if response == True:
                messages.success(request, "Saved Successfully")
                return redirect("AppraisalDetails", pk=pk)
            messages.error(request, f"{response}")
            return redirect("AppraisalDetails", pk=pk)
        except Exception as e:
            print(e)
            self.logger.error(f"{e}")
            messages.error(request, f"{e}")
            return redirect("AppraisalDetails", pk=pk)


class FnSupervisor1Comments(UserObjectMixins, View):
    logger = logging.getLogger("appraisal")

    def post(self, request, pk):
        try:
            soap_headers = request.session["soap_headers"]
            myUserID = request.session["User_ID"]
            myAction = request.POST.get("myAction")
            employeeNo = request.session["Employee_No_"]
            recoRewardSanction = int(request.POST.get("recoRewardSanction"))
            comments = request.POST.get("comments")
            otherRewardSanction = request.POST.get("otherRewardSanction")
            isMidYear = False

            if not otherRewardSanction or otherRewardSanction == "":
                otherRewardSanction = ""

            response = self.make_appraisal_soap_request(
                soap_headers,
                "FnSupervisor1Comments",
                myUserID,
                myAction,
                pk,
                employeeNo,
                comments,
                recoRewardSanction,
                otherRewardSanction,
                isMidYear,
            )
            if response == True:
                messages.success(request, "Saved Successfully")
                return redirect("AppraisalDetails", pk=pk)
            messages.error(request, f"{response}")
            return redirect("AppraisalDetails", pk=pk)
        except Exception as e:
            print(e)
            self.logger.error(f"{e}")
            messages.error(request, f"{e}")
            return redirect("AppraisalDetails", pk=pk)


class FnSupervisor2Comments(UserObjectMixins, View):
    logger = logging.getLogger("appraisal")

    def post(self, request, pk):
        try:
            soap_headers = request.session["soap_headers"]
            myUserID = request.session["User_ID"]
            myAction = request.POST.get("myAction")
            employeeNo = request.session["Employee_No_"]
            comments = request.POST.get("comments")
            isMidYear = False

            response = self.make_appraisal_soap_request(
                soap_headers,
                "FnSupervisor2Comments",
                myUserID,
                myAction,
                pk,
                employeeNo,
                comments,
                isMidYear,
            )
            if response == True:
                messages.success(request, "Saved Successfully")
                return redirect("AppraisalDetails", pk=pk)
            messages.error(request, f"{response}")
            return redirect("AppraisalDetails", pk=pk)
        except Exception as e:
            print(e)
            self.logger.error(f"{e}")
            messages.error(request, f"{e}")
            return redirect("AppraisalDetails", pk=pk)

import asyncio
import base64
import logging
import aiohttp
from django.shortcuts import render, redirect
from datetime import datetime
import requests
import json
from django.conf import settings as config
import datetime as dt
from django.contrib import messages
from django.http import HttpResponse, JsonResponse
import io as BytesIO
import secrets
import string
from django.views import View
from myRequest.views import UserObjectMixins
from asgiref.sync import sync_to_async
import datetime as p9Years
from django.core.cache import cache


# Create your views here.
class Leave_Request(UserObjectMixins, View):
    async def get(self, request):
        try:
            UserId = await sync_to_async(request.session.__getitem__)("User_ID")
            full_name = await sync_to_async(request.session.__getitem__)("full_name")
            openLeave = []
            approvedLeave = []
            Leave = []
            pendingLeave = []
            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")

            async with aiohttp.ClientSession() as session:
                task_get_leave = asyncio.ensure_future(
                    self.fetch_one_filtered_data(
                        session, "/QyLeaveApplications", "User_ID", "eq", UserId
                    )
                )
                task_get_leave_types = asyncio.ensure_future(
                    self.simple_fetch_data(session, "/QyLeaveTypes")
                )
                task3 = asyncio.ensure_future(
                    self.simple_fetch_data(session, "/QyEmployees")
                )

                response = await asyncio.gather(
                    task_get_leave, task_get_leave_types, task3
                )

                openLeave = [x for x in response[0]["data"] if x["Status"] == "Open"]
                pendingLeave = [
                    x for x in response[0]["data"] if x["Status"] == "Pending Approval"
                ]
                approvedLeave = [
                    x for x in response[0]["data"] if x["Status"] == "Released"
                ]
                Leave = [x for x in response[1]]
                directorReliever = [x for x in response[2] if x["User_ID"] != UserId]
        except KeyError:
            messages.info(request, "Session Expired. Please Login")
            return redirect("auth")
        except requests.exceptions.ConnectionError as e:
            print(e)

        ctx = {
            "today": self.todays_date,
            "res": openLeave,
            "response": approvedLeave,
            "pending": pendingLeave,
            "full": full_name,
            "encoded_string": encoded_string,
            "image_format": image_format,
            "leave": Leave,
            "directorReliever": directorReliever,
        }
        return render(request, "leave.html", ctx)

    async def post(self, request):
        try:
            soap_headers = await sync_to_async(request.session.__getitem__)(
                "soap_headers"
            )
            applicationNo = request.POST.get("applicationNo")
            employeeNo = await sync_to_async(request.session.__getitem__)(
                "Employee_No_"
            )
            usersId = await sync_to_async(request.session.__getitem__)("User_ID")
            dimension3 = request.POST.get("dimension3")
            leaveType = request.POST.get("leaveType")
            plannerStartDate = datetime.strptime(request.POST.get("plannerStartDate"), "%Y-%m-%d").date()
            daysApplied = request.POST.get("daysApplied")
            isReturnSameDay = eval(request.POST.get("isReturnSameDay"))
            myAction = request.POST.get("myAction")
            directorReliever = request.POST.get("directorReliever")

            if not daysApplied or isReturnSameDay == True:
                daysApplied = 1

            if not directorReliever:
                directorReliever = ""

            response = self.make_soap_request(
                soap_headers,
                "FnLeaveApplication",
                applicationNo,
                employeeNo,
                usersId,
                dimension3,
                leaveType,
                plannerStartDate,
                int(daysApplied),
                isReturnSameDay,
                myAction,
                directorReliever,
            )
            if request.META.get("HTTP_X_REQUESTED_WITH") == "XMLHttpRequest":
                if response != "0" and response != None and response != "":
                    return JsonResponse({"response": str(response)}, safe=False)
                return JsonResponse({"error": str(response)}, safe=False)
            else:
                if response != "0" and response != None and response != "":
                    messages.success(request, "Success")
                    return redirect("LeaveDetail", pk=response)
                else:
                    messages.error(request, f"{response}")
                    return redirect("LeaveDetail", pk=applicationNo)
        except Exception as e:
            logging.exception(e)
            if request.META.get("HTTP_X_REQUESTED_WITH") == "XMLHttpRequest":
                return JsonResponse({"error": str(e)}, safe=False)
            else:
                messages.error(request, f"{e}")
                return redirect("leave")


class Leave_Data(UserObjectMixins, View):
    async def get(self, request):
        try:
            UserId = await sync_to_async(request.session.__getitem__)("User_ID")
            Leave = []
            async with aiohttp.ClientSession() as session:
                task_get_leave = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyLeaveApplications", "User_ID", "eq", UserId
                    )
                )

                response = await asyncio.gather(task_get_leave)

                Leave = [x for x in response[0]]
                return JsonResponse(Leave, safe=False)

        except Exception as e:
            logging.exception(e)
            return JsonResponse({"error": str(e)}, safe=False)


class Leave_Approvers_Data(UserObjectMixins, View):
    async def get(self, request, pk):
        try:
            Approvers = []
            async with aiohttp.ClientSession() as session:
                task_get_leave_approvers = asyncio.ensure_future(
                    self.fetch_one_filtered_data(
                        session, "/QyApprovalEntries", "Document_No_", "eq", pk
                    )
                )

                response = await asyncio.gather(task_get_leave_approvers)

                Approvers = [x for x in response[0]["data"] if x["Status"] == "Open"]

                return JsonResponse(Approvers, safe=False)

        except Exception as e:
            logging.exception(e)
            return JsonResponse({"error": str(e)}, safe=False)


class FnLeaveBalances(UserObjectMixins, View):
    def post(self, request):
        try:
            soap_headers = request.session["soap_headers"]
            Employee_No_ = request.session["Employee_No_"]

            response = self.make_soap_request(
                soap_headers, "FnLeaveBalances", Employee_No_
            )
            if response.isnumeric():
                return JsonResponse(response, safe=False)
            else:
                return JsonResponse(0, safe=False)
        except Exception as e:
            print(e)
            return JsonResponse(0, safe=False)


class LeaveDetail(UserObjectMixins, View):
    def get(self, request, pk):
        try:
            userId = request.session["User_ID"]
            full_name = request.session["full_name"]
            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")
            HOD_User = request.session["HOD_User"]

            response = self.double_filtered_data(
                "/QyLeaveApplications",
                "Application_No",
                "eq",
                pk,
                "and",
                "User_ID",
                "eq",
                userId,
            )
            for leave in response[1]:
                res = leave

            res_approver = self.one_filter(
                "/QyApprovalEntries", "Document_No_", "eq", pk
            )
            Approvers = [x for x in res_approver[1]]

            res_file = self.one_filter("/QyDocumentAttachments", "No_", "eq", pk)
            allFiles = [x for x in res_file[1]]

            RejectedResponse = self.one_filter(
                "/QyApprovalCommentLines", "Document_No_", "eq", pk
            )

            Comments = [x for x in RejectedResponse[1]]

            QyLeaveTypes = config.O_DATA.format("/QyLeaveTypes")
            LeaveTypesResponse = self.get_object(QyLeaveTypes)

            Leave = [x for x in LeaveTypesResponse["value"]]

            QyEmployees = config.O_DATA.format("/QyEmployees")
            EmployeesResponse = self.get_object(QyEmployees)

            directorReliever = [
                x for x in EmployeesResponse["value"] if x["User_ID"] != userId
            ]

        except KeyError:
            messages.info(request, "Session Expired. Please Login")
            return redirect("auth")
        except requests.exceptions.ConnectionError as e:
            print(e)
            messages.error(request, "500 Server Error, Try Again")
            return redirect("leave")

        ctx = {
            "res": res,
            "Approvers": Approvers,
            "full": full_name,
            "file": allFiles,
            "Comments": Comments,
            "encoded_string": encoded_string,
            "image_format": image_format,
            "leave": Leave,
            "directorReliever": directorReliever,
            "HOD_User": HOD_User,
        }
        return render(request, "leaveDetail.html", ctx)

    def post(self, request, pk):
        try:
            soap_headers = request.session["soap_headers"]
            attachments = request.FILES.getlist("attachment")
            tableID = 52177494
            attachment_names = []
            response = False
            for file in attachments:
                fileName = file.name
                attachment_names.append(fileName)
                attachment = base64.b64encode(file.read())
                response = self.upload_attachment(
                    soap_headers,
                    pk,
                    fileName,
                    attachment,
                    tableID,
                    request.session["User_ID"],
                )
            if response is not None:
                if response == True:
                    messages.success(
                        request,
                        "Uploaded {} attachments successfully".format(len(attachments)),
                    )
                    return redirect("LeaveDetail", pk=pk)
                messages.error(request, "Upload failed: {}".format(response))
                return redirect("LeaveDetail", pk=pk)
            messages.error(request, "Upload failed: Response from server was None")
            return redirect("LeaveDetail", pk=pk)
        except Exception as e:
            messages.error(request, "Upload failed: {}".format(e))
            logging.exception(e)
            return redirect("LeaveDetail", pk=pk)


class LeaveAttachments(UserObjectMixins, View):
    async def get(self, request, pk):
        try:
            Attachments = []
            async with aiohttp.ClientSession() as session:
                task_get_leave_attachments = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyDocumentAttachments", "No_", "eq", pk
                    )
                )

                response = await asyncio.gather(task_get_leave_attachments)

                Attachments = [x for x in response[0]]
                return JsonResponse(Attachments, safe=False)
        except Exception as e:
            logging.exception(e)
            return JsonResponse({"error": str(e)}, safe=False)

    async def post(self, request, pk):
        try:
            soap_headers = await sync_to_async(request.session.__getitem__)(
                "soap_headers"
            )
            attachments = request.FILES.getlist("attachment")
            tableID = 52177494
            attachment_names = []
            response = False
            for file in attachments:
                fileName = file.name
                attachment_names.append(fileName)
                attachment = base64.b64encode(file.read())
                response = self.upload_attachment(
                    soap_headers,
                    pk,
                    fileName,
                    attachment,
                    tableID,
                    request.session["User_ID"],
                )
            print(response)
            if response is not None:
                if response == True:
                    message = "Uploaded {} attachments successfully".format(
                        len(attachments)
                    )
                    return JsonResponse({"success": True, "message": message})
                error = "Upload failed: {}".format(response)
                return JsonResponse({"success": False, "error": error})
            error = "Upload failed: Response from server was None"
            return JsonResponse({"success": False, "error": error})
        except Exception as e:
            error = "Upload failed: {}".format(e)
            logging.exception(e)
            return JsonResponse({"success": False, "error": error})


class DeleteLeaveAttachment(UserObjectMixins, View):
    def post(self, request, pk):
        if request.method == "POST":
            try:
                soap_headers = request.session["soap_headers"]
                docID = int(request.POST.get("docID"))
                tableID = int(request.POST.get("tableID"))
                response = self.delete_attachment(soap_headers, pk, docID, tableID)
                if response == True:
                    messages.success(request, "Deleted Successfully")
                    return redirect("LeaveDetail", pk=pk)
                messages.error(request, response)

            except Exception as e:
                messages.error(request, e)
                print(e)
        return redirect("LeaveDetail", pk=pk)


class RemoveAttachment(UserObjectMixins, View):
    def post(self, request):
        try:
            soap_headers = request.session["soap_headers"]
            docID = int(request.POST.get("docID"))
            tableID = int(request.POST.get("tableID"))
            leaveCode = request.POST.get("leaveCode")
            response = self.delete_attachment(soap_headers, leaveCode, docID, tableID)
            if response == True:
                return JsonResponse(
                    {"success": True, "message": "Deleted successfully"}
                )
            return JsonResponse({"success": False, "message": f"{response}"})
        except Exception as e:
            error = "Upload failed: {}".format(e)
            logging.exception(e)
            return JsonResponse({"success": False, "error": error})


class LeaveApproval(UserObjectMixins, View):
    def post(self, request, pk):
        if request.method == "POST":
            try:
                soap_headers = request.session["soap_headers"]
                employeeNo = request.session["Employee_No_"]
                applicationNo = request.POST.get("applicationNo")

                response = self.make_soap_request(
                    soap_headers, "FnRequestLeaveApproval", employeeNo, applicationNo
                )
                if response == True:
                    messages.success(request, "Request Successful")
                    return redirect("LeaveDetail", pk=pk)
                messages.error(request, response)
                return redirect("LeaveDetail", pk=pk)
            except Exception as e:
                messages.error(request, e)
                print(e)
        return redirect("LeaveDetail", pk=pk)


class LeaveApprovalRequest(UserObjectMixins, View):
    def post(self, request):
        try:
            soap_headers = request.session["soap_headers"]
            employeeNo = request.session["Employee_No_"]
            applicationNo = request.POST.get("leaveCode")

            response = self.make_soap_request(
                soap_headers, "FnRequestLeaveApproval", employeeNo, applicationNo
            )
            if response == True:
                return JsonResponse(
                    {"success": True, "message": "Approval request sent successfully"}
                )
        except Exception as e:
            error = "Upload failed: {}".format(e)
            logging.exception(e)
            return JsonResponse({"success": False, "error": error})


class LeaveCancelApproval(UserObjectMixins, View):
    def post(self, request, pk):
        try:
            if request.method == "POST":
                employeeNo = request.session["Employee_No_"]
                soap_headers = request.session["soap_headers"]
                applicationNo = request.POST.get("applicationNo")

            response = self.make_soap_request(
                soap_headers, "FnCancelLeaveApproval", employeeNo, applicationNo
            )
            if response == True:
                messages.success(request, "Success")
                return redirect("LeaveDetail", pk=pk)
            messages.error(request, response)
            return redirect("LeaveDetail", pk=pk)
        except Exception as e:
            messages.error(request, e)
            print(e)
            return redirect("LeaveDetail", pk=pk)


class CancelApprovalForm(UserObjectMixins, View):
    def post(self, request):
        try:
            soap_headers = request.session["soap_headers"]
            employeeNo = request.session["Employee_No_"]
            applicationNo = request.POST.get("leaveCode")

            response = self.make_soap_request(
                soap_headers, "FnCancelLeaveApproval", employeeNo, applicationNo
            )
            if response == True:
                return JsonResponse(
                    {"success": True, "message": "Cancel Request Successful"}
                )
        except Exception as e:
            error = "Upload failed: {}".format(e)
            logging.exception(e)
            return JsonResponse({"success": False, "error": error})


class Training_Request(UserObjectMixins, View):
    async def get(self, request):
        try:
            full_name = await sync_to_async(request.session.__getitem__)("full_name")
            empNo = await sync_to_async(request.session.__getitem__)("Employee_No_")
            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")
            Local = []
            Foreign = []
            async with aiohttp.ClientSession() as session:
                get_trainings_task = asyncio.ensure_future(
                    self.fetch_one_filtered_data(
                        session, "/QyTrainingRequests", "Employee_No", "eq", empNo
                    )
                )
                task_get_training_needs = asyncio.ensure_future(
                    self.simple_fetch_data(session, "/QyTrainingNeeds")
                )
                task_get_destinations = asyncio.ensure_future(
                    self.simple_fetch_data(session, "/QyDestinations")
                )
                response = await asyncio.gather(
                    get_trainings_task, task_get_training_needs, task_get_destinations
                )

                openTraining = [x for x in response[0]["data"] if x["Status"] == "Open"]
                pendingTraining = [
                    x for x in response[0]["data"] if x["Status"] == "Pending Approval"
                ]
                approvedTraining = [
                    x for x in response[0]["data"] if x["Status"] == "Released"
                ]
                trains = [x for x in response[1]]
                Local = [x for x in response[2] if x["Destination_Type"] == "Local"]
                Foreign = [x for x in response[2] if x["Destination_Type"] == "Foreign"]

        except KeyError as e:
            print(e)
            messages.info(request, "Session Expired. Please Login")
            return redirect("auth")
        except Exception as e:
            messages.error(request, "Server failed")
            logging.exception(e)
            return redirect("dashboard")

        ctx = {
            "today": self.todays_date,
            "res": openTraining,
            "response": approvedTraining,
            "train": trains,
            "pending": pendingTraining,
            "full": full_name,
            "local": Local,
            "foreign": Foreign,
            "encoded_string": encoded_string,
            "image_format": image_format,
        }
        return render(request, "training.html", ctx)

    async def post(self, request):
        try:
            soap_headers = await sync_to_async(request.session.__getitem__)(
                "soap_headers"
            )
            employeeNo = await sync_to_async(request.session.__getitem__)(
                "Employee_No_"
            )
            usersId = await sync_to_async(request.session.__getitem__)("User_ID")
            requestNo = request.POST.get("requestNo")
            isAdhoc = eval(request.POST.get("isAdhoc"))
            trainingNeed = request.POST.get("trainingNeed")
            myAction = request.POST.get("myAction")

            if not trainingNeed:
                trainingNeed = "none"

            response = self.make_soap_request(
                soap_headers,
                "FnTrainingRequest",
                requestNo,
                employeeNo,
                usersId,
                isAdhoc,
                trainingNeed,
                myAction,
            )
            if response != "0" and response != None and response != "":
                return JsonResponse({"response": str(response)}, safe=False)
            return JsonResponse({"error": str(response)}, safe=False)
        except Exception as e:
            logging.exception(e)
            return JsonResponse({"error": str(e)}, safe=False)


class Training_Data(UserObjectMixins, View):
    async def get(self, request):
        try:
            empNo = await sync_to_async(request.session.__getitem__)("Employee_No_")
            Training = []
            async with aiohttp.ClientSession() as session:
                task_get_training = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyTrainingRequests", "Employee_No", "eq", empNo
                    )
                )

                response = await asyncio.gather(task_get_training)

                Training = [x for x in response[0]]

                return JsonResponse(Training, safe=False)

        except Exception as e:
            logging.exception(e)
            return JsonResponse({"error": str(e)}, safe=False)


class Destinations(UserObjectMixins, View):
    async def get(self, request):
        try:
            travelType = request.GET.get("travelType")
            Destination_Type = "Local"
            if travelType == "1":
                Destination_Type = "Local"
            elif travelType == "2":
                Destination_Type = "Foreign"
            else:
                Destination_Type = Destination_Type
            Destination = []
            async with aiohttp.ClientSession() as session:
                task_get_destinations = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session,
                        "/QyDestinations",
                        "Destination_Type",
                        "eq",
                        Destination_Type,
                    )
                )

                response = await asyncio.gather(task_get_destinations)

                Destination = [x for x in response[0]]

                return JsonResponse(Destination, safe=False)

        except Exception as e:
            logging.exception(e)
            return JsonResponse({"error": str(e)}, safe=False)


class TrainingDetail(UserObjectMixins, View):
    async def get(self, request, pk):
        try:
            employeeNo = await sync_to_async(request.session.__getitem__)(
                "Employee_No_"
            )
            full_name = await sync_to_async(request.session.__getitem__)("full_name")
            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")
            res = {}
            Approvers = []
            Local = []
            Foreign = []
            Comments = []
            openLines = []

            async with aiohttp.ClientSession() as session:
                task_get_training = asyncio.ensure_future(
                    self.simple_double_filtered_data(
                        session,
                        "/QyTrainingRequests",
                        "Request_No_",
                        "eq",
                        pk,
                        "and",
                        "Employee_No",
                        "eq",
                        employeeNo,
                    )
                )
                task_get_approvers = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyApprovalEntries", "Document_No_", "eq", pk
                    )
                )
                task_get_destinations = asyncio.ensure_future(
                    self.simple_fetch_data(session, "/QyDestinations")
                )
                task_get_approval_comments = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyApprovalCommentLines", "Document_No_", "eq", pk
                    )
                )
                task_get_training_lines = asyncio.ensure_future(
                    self.simple_double_filtered_data(
                        session,
                        "/QyTrainingNeedsRequest",
                        "Source_Document_No",
                        "eq",
                        pk,
                        "and",
                        "Employee_No",
                        "eq",
                        employeeNo,
                    )
                )
                task_get_attachments = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyDocumentAttachments", "No_", "eq", pk
                    )
                )
                response = await asyncio.gather(
                    task_get_training,
                    task_get_approvers,
                    task_get_destinations,
                    task_get_approval_comments,
                    task_get_training_lines,
                    task_get_attachments,
                )

                for training in response[0]:
                    res = training
                Approvers = [x for x in response[1]]

                Local = [x for x in response[2] if x["Destination_Type"] == "Local"]
                Foreign = [x for x in response[2] if x["Destination_Type"] == "Foreign"]
                Comments = [x for x in response[3]]
                openLines = [x for x in response[4]]
                allFiles = [x for x in response[5]]
        except KeyError as e:
            logging.exception(e)
            messages.info(request, "Session Expired. Please Login")
            return redirect("auth")
        except Exception as e:
            messages.error(request, "Failed, non-200 error")
            logging.exception(e)
            return redirect("training_request")

        ctx = {
            "today": self.todays_date,
            "res": res,
            "Approvers": Approvers,
            "full": full_name,
            "file": allFiles,
            "line": openLines,
            "local": Local,
            "foreign": Foreign,
            "Comments": Comments,
            "encoded_string": encoded_string,
            "image_format": image_format,
        }
        return render(request, "trainingDetail.html", ctx)

    async def post(self, request, pk):
        try:
            soap_headers = await sync_to_async(request.session.__getitem__)(
                "soap_headers"
            )
            employeeNo = await sync_to_async(request.session.__getitem__)(
                "Employee_No_"
            )
            requestNo = pk
            no = request.POST.get("no")
            trainingName = request.POST.get("trainingName")
            trainingArea = request.POST.get("trainingArea")
            trainingObjectives = request.POST.get("trainingObjectives")
            venue = request.POST.get("venue")
            provider = request.POST.get("provider")
            myAction = request.POST.get("myAction")
            startDate = datetime.strptime(
                (request.POST.get("startDate")), "%Y-%m-%d"
            ).date()
            endDate = datetime.strptime(
                (request.POST.get("endDate")), "%Y-%m-%d"
            ).date()
            destination = request.POST.get("destination")
            OtherDestinationName = request.POST.get("OtherDestinationName")
            trainingCost = float(request.POST.get("trainingCost"))
            sponsor = int(request.POST.get("sponsor"))

            if not destination:
                destination = "none"

            if not venue:
                venue = "Online"

            if OtherDestinationName:
                destination = OtherDestinationName
            if not trainingCost:
                trainingCost = 0

            response = self.make_soap_request(
                soap_headers,
                "FnAdhocTrainingNeedRequest",
                requestNo,
                no,
                employeeNo,
                trainingName,
                trainingArea,
                trainingObjectives,
                venue,
                provider,
                myAction,
                sponsor,
                startDate,
                endDate,
                destination,
                trainingCost,
            )
            if response == True:
                messages.success(request, "Success")
                return redirect("TrainingDetail", pk=pk)
            if response == False:
                messages.error(request, "Failed, non-201 error")
                return redirect("TrainingDetail", pk=pk)
        except Exception as e:
            messages.error(request, "Failed, non-201 error")
            logging.exception(e)
            return redirect("TrainingDetail", pk=pk)


class TrainingLines(UserObjectMixins, View):
    async def get(self, request, pk):
        try:
            employeeNo = await sync_to_async(request.session.__getitem__)(
                "Employee_No_"
            )
            Lines = []
            async with aiohttp.ClientSession() as session:
                task_get_training_lines = asyncio.ensure_future(
                    self.simple_double_filtered_data(
                        session,
                        "/QyTrainingNeedsRequest",
                        "Source_Document_No",
                        "eq",
                        pk,
                        "and",
                        "Employee_No",
                        "eq",
                        employeeNo,
                    )
                )

                response = await asyncio.gather(task_get_training_lines)

                Lines = [x for x in response[0]]

                return JsonResponse(Lines, safe=False)

        except Exception as e:
            logging.exception(e)
            return JsonResponse({"error": str(e)}, safe=False)

    async def post(self, request, pk):
        try:
            soap_headers = await sync_to_async(request.session.__getitem__)(
                "soap_headers"
            )
            employeeNo = await sync_to_async(request.session.__getitem__)(
                "Employee_No_"
            )
            requestNo = pk
            no = request.POST.get("no")
            trainingName = request.POST.get("trainingName")
            trainingArea = request.POST.get("trainingArea")
            trainingObjectives = request.POST.get("trainingObjectives")
            venue = request.POST.get("venue")
            provider = request.POST.get("provider")
            myAction = request.POST.get("myAction")
            startDate = datetime.strptime(
                (request.POST.get("startDate")), "%Y-%m-%d"
            ).date()
            endDate = datetime.strptime(
                (request.POST.get("endDate")), "%Y-%m-%d"
            ).date()
            destination = request.POST.get("destination")
            OtherDestinationName = request.POST.get("OtherDestinationName")
            trainingCost = float(request.POST.get("trainingCost"))
            sponsor = int(request.POST.get("sponsor"))
            trainType = request.POST.get("trainType")

            if not trainType or trainType == "2":
                destination = "none"
                venue = "Online"

            if OtherDestinationName:
                destination = OtherDestinationName
            if not trainingCost:
                trainingCost = 0

            response = self.make_soap_request(
                soap_headers,
                "FnAdhocTrainingNeedRequest",
                requestNo,
                no,
                employeeNo,
                trainingName,
                trainingArea,
                trainingObjectives,
                venue,
                provider,
                myAction,
                sponsor,
                startDate,
                endDate,
                destination,
                trainingCost,
            )

            if response == True:
                return JsonResponse({"success": True, "message": "added successfully"})
            return JsonResponse({"success": False, "message": f"{response}"})
        except Exception as e:
            error = "Upload failed: {}".format(e)
            logging.exception(e)
            return JsonResponse({"success": False, "error": error})


class UploadTrainingAttachment(UserObjectMixins, View):
    def post(self, request, pk):
        try:
            attachments = request.FILES.getlist("attachment")
            soap_headers = request.session["soap_headers"]
            tableID = 52177501
            attachment_names = []
            response = False

            for file in attachments:
                fileName = file.name
                attachment_names.append(fileName)
                attachment = base64.b64encode(file.read())

                response = self.upload_attachment(
                    soap_headers,
                    pk,
                    fileName,
                    attachment,
                    tableID,
                    request.session["User_ID"],
                )
            if response is not None:
                if response == True:
                    messages.success(
                        request,
                        "Uploaded {} attachments successfully".format(len(attachments)),
                    )
                    return redirect("TrainingDetail", pk=pk)
                messages.error(request, "Upload failed: {}".format(response))
                return redirect("TrainingDetail", pk=pk)
            messages.error(request, "Upload failed: Response from server was None")
            return redirect("TrainingDetail", pk=pk)
        except Exception as e:
            messages.error(request, "Upload failed: {}".format(e))
            logging.exception(e)
            return redirect("TrainingDetail", pk=pk)


class Attachments(UserObjectMixins, View):
    async def get(self, request, pk):
        try:
            Attachments = []
            async with aiohttp.ClientSession() as session:
                task_get_leave_attachments = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyDocumentAttachments", "No_", "eq", pk
                    )
                )

                response = await asyncio.gather(task_get_leave_attachments)

                Attachments = [x for x in response[0]]
                return JsonResponse(Attachments, safe=False)

        except Exception as e:
            logging.exception(e)
            return JsonResponse({"error": str(e)}, safe=False)

    async def post(self, request, pk):
        try:
            soap_headers = await sync_to_async(request.session.__getitem__)(
                "soap_headers"
            )
            userID = await sync_to_async(request.session.__getitem__)("User_ID")
            attachments = request.FILES.getlist("attachment")
            tableID = int(request.POST.get("tableID"))
            attachment_names = []
            response = False
            for file in attachments:
                fileName = file.name
                attachment_names.append(fileName)
                attachment = base64.b64encode(file.read())
                response = self.upload_attachment(
                    soap_headers, pk, fileName, attachment, tableID, userID
                )
            if response is not None:
                if response == True:
                    message = "Uploaded {} attachments successfully".format(
                        len(attachments)
                    )
                    return JsonResponse({"success": True, "message": message})
                error = "Upload failed: {}".format(response)
                return JsonResponse({"success": False, "error": error})
            error = "Upload failed: Response from server was None"
            return JsonResponse({"success": False, "error": error})
        except Exception as e:
            error = "Upload failed: {}".format(e)
            logging.exception(e)
            return JsonResponse({"success": False, "error": error})


class FnAdhocLineDelete(UserObjectMixins, View):
    def post(self, request, pk):
        try:
            requestNo = pk
            soap_headers = request.session["soap_headers"]
            needNo = request.POST.get("needNo")

            response = self.make_soap_request(
                soap_headers, "FnDeleteAdhocTrainingNeedRequest", needNo, requestNo
            )
            if response == True:
                messages.success(request, "Successfully Deleted")
                return redirect("TrainingDetail", pk=pk)
            messages.success(request, response)
            return redirect("TrainingDetail", pk=pk)
        except Exception as e:
            messages.error(request, e)
            print(e)
            return redirect("TrainingDetail", pk=pk)


class RemoveTrainingLine(UserObjectMixins, View):
    def post(self, request, pk):
        try:
            requestNo = pk
            soap_headers = request.session["soap_headers"]
            needNo = request.POST.get("needNo")

            response = self.make_soap_request(
                soap_headers, "FnDeleteAdhocTrainingNeedRequest", needNo, requestNo
            )
            print(response)
            if response == True:
                return JsonResponse(
                    {"success": True, "message": "Deleted successfully"}
                )
            return JsonResponse({"success": False, "message": f"{response}"})
        except Exception as e:
            error = "Upload failed: {}".format(e)
            logging.exception(e)
            return JsonResponse({"success": False, "error": error})


class TrainingApproval(UserObjectMixins, View):
    async def post(self, request, pk):
        try:
            soap_headers = await sync_to_async(request.session.__getitem__)(
                "soap_headers"
            )
            myUserID = await sync_to_async(request.session.__getitem__)("User_ID")
            trainingNo = request.POST.get("trainingNo")

            response = self.make_soap_request(
                soap_headers, "FnRequestTrainingApproval", myUserID, trainingNo
            )
            if response == True:
                messages.success(request, "Approval Request Successfully Sent")
                return redirect("TrainingDetail", pk=pk)
            if response == False:
                messages.error(request, "Failed, non-201 error")
                return redirect("TrainingDetail", pk=pk)
        except Exception as e:
            messages.error(request, "Failed, server error")
            logging.exception(e)
            return redirect("TrainingDetail", pk=pk)


class TrainingApprovalRequest(UserObjectMixins, View):
    def post(self, request):
        try:
            soap_headers = request.session["soap_headers"]
            myUserID = request.session["User_ID"]
            trainingNo = request.POST.get("trainingNo")

            response = self.make_soap_request(
                soap_headers, "FnRequestTrainingApproval", myUserID, trainingNo
            )
            if response == True:
                return JsonResponse(
                    {"success": True, "message": "Approval request sent successfully"}
                )
        except Exception as e:
            error = "Upload failed: {}".format(e)
            logging.exception(e)
            return JsonResponse({"success": False, "error": error})


class TrainingCancelApproval(UserObjectMixins, View):
    async def post(self, request, pk):
        try:
            soap_headers = await sync_to_async(request.session.__getitem__)(
                "soap_headers"
            )
            myUserID = await sync_to_async(request.session.__getitem__)("User_ID")
            trainingNo = request.POST.get("trainingNo")

            response = self.make_soap_request(
                soap_headers, "FnCancelTrainingApproval", myUserID, trainingNo
            )
            if response == True:
                messages.success(request, "Cancel Request Successful")
                return redirect("TrainingDetail", pk=pk)
            if response == False:
                messages.error(request, "Failed, non-201 error")
                return redirect("TrainingDetail", pk=pk)
        except Exception as e:
            messages.error(request, "Failed, server error")
            logging.exception(e)
            return redirect("TrainingDetail", pk=pk)


class CancelTrainingApproval(UserObjectMixins, View):
    def post(self, request):
        try:
            soap_headers = request.session["soap_headers"]
            myUserID = request.session["User_ID"]
            trainingNo = request.POST.get("trainingNo")

            response = self.make_soap_request(
                soap_headers, "FnCancelTrainingApproval", myUserID, trainingNo
            )
            if response == True:
                return JsonResponse(
                    {"success": True, "message": "Cancel Request Successful"}
                )
        except Exception as e:
            error = "Upload failed: {}".format(e)
            logging.exception(e)
            return JsonResponse({"success": False, "error": error})


class ApproversData(UserObjectMixins, View):
    async def get(self, request, pk):
        try:
            Approvers = []
            async with aiohttp.ClientSession() as session:
                task_get_leave_approvers = asyncio.ensure_future(
                    self.fetch_one_filtered_data(
                        session, "/QyApprovalEntries", "Document_No_", "eq", pk
                    )
                )

                response = await asyncio.gather(task_get_leave_approvers)

                Approvers = [x for x in response[0]["data"] if x["Status"] == "Open"]
                return JsonResponse(Approvers, safe=False)

        except Exception as e:
            logging.exception(e)
            return JsonResponse({"error": str(e)}, safe=False)


class PayrollDocuments(UserObjectMixins, View):
    async def get(self, request):
        try:
            full_name = await sync_to_async(request.session.__getitem__)("full_name")
            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")

            async with aiohttp.ClientSession() as session:
                task_get_closed_payroll_period = asyncio.ensure_future(
                    self.simple_fetch_data(
                        session,
                        "/QyPayrollPeriods?$filter=Closed%20eq%20true%20and%20Status%20eq%20%27Approved%27",
                    )
                )
                response = await asyncio.gather(task_get_closed_payroll_period)
                payroll_periods = response[0]
                years = list(
                    set(
                        p9Years.datetime.strptime(
                            period["Starting_Date"], "%Y-%m-%d"
                        ).year
                        for period in payroll_periods
                    )
                )
                p9_years = [{"year": int(year)} for year in years]

                ctx = {
                    "today": self.todays_date,
                    "full": full_name,
                    "payroll_periods": payroll_periods,
                    "p9_years": p9_years,
                    "encoded_string": encoded_string,
                    "image_format": image_format,
                }
        except KeyError as e:
            messages.info(request, "Session Expired. Please Login")
            return redirect("auth")
        except Exception as e:
            messages.error(request, "Failed, non-200 error")
            logging.exception(e)
            return redirect("dashboard")
        return render(request, "payroll_docs.html", ctx)

    async def post(self, request):
        try:
            soap_headers = await sync_to_async(request.session.__getitem__)(
                "soap_headers"
            )
            employeeNo = await sync_to_async(request.session.__getitem__)(
                "Employee_No_"
            )
            startDate = request.POST.get("startDate")
            document_type = int(request.POST.get("document_type"))

            if document_type == 1:
                filenameFromApp = f"Payslip_For_{startDate}.pdf"
                response = self.make_soap_request(
                    soap_headers,
                    "FnGeneratePayslip",
                    employeeNo,
                    filenameFromApp,
                    startDate,
                )

            elif document_type == 2:
                year = int(startDate[0:4])
                filenameFromApp = f"P9_For_{year}.pdf"
                response = self.make_soap_request(
                    soap_headers, "FnGeneratePNine", employeeNo, filenameFromApp, year
                )

            elif document_type == 3:
                year = int(startDate[0:4])
                filenameFromApp = f"P9_For_{year}.pdf"
                response = self.make_soap_request(
                    soap_headers, "FnGeneratePNine25", employeeNo, filenameFromApp, year
                )
            content = base64.b64decode(response)

            # Set the content type for PDF files
            content_type = "application/pdf"

            # Use HttpResponse with 'inline' disposition type
            response = HttpResponse(content, content_type=content_type)
            response["Content-Disposition"] = f'inline; filename="{filenameFromApp}"'
            return response

        except KeyError as e:
            messages.info(request, "Session Expired. Please Login")
            return redirect("auth")
        except Exception as e:
            messages.error(request, f"{e}")
            logging.exception(e)
            return redirect("PayrollDocuments")


class FnGenerateLeaveReport(UserObjectMixins, View):
    def post(self, request, pk):
        try:
            employeeNo = request.session["Employee_No_"]
            soap_headers = request.session["soap_headers"]
            nameChars = "".join(
                secrets.choice(string.ascii_uppercase + string.digits) for i in range(5)
            )
            filenameFromApp = pk + str(nameChars) + ".pdf"

            response = self.make_soap_request(
                soap_headers, "FnGenerateLeaveReport", employeeNo, filenameFromApp, pk
            )
            buffer = BytesIO.BytesIO()
            content = base64.b64decode(response)
            buffer.write(content)
            responses = HttpResponse(
                buffer.getvalue(),
                content_type="application/pdf",
            )
            responses["Content-Disposition"] = f"inline;filename={filenameFromApp}"
            return responses
        except Exception as e:
            messages.error(request, e)
            print(e)
            return redirect("LeaveDetail", pk=pk)


class FnGenerateTrainingReport(UserObjectMixins, View):
    def post(self, request, pk):
        try:
            nameChars = "".join(
                secrets.choice(string.ascii_uppercase + string.digits) for i in range(5)
            )
            employeeNo = request.session["Employee_No_"]
            soap_headers = request.session["soap_headers"]

            filenameFromApp = pk + str(nameChars) + ".pdf"
            response = self.make_soap_request(
                soap_headers,
                "FnGenerateTrainingReport",
                employeeNo,
                filenameFromApp,
                pk,
            )
            buffer = BytesIO.BytesIO()
            content = base64.b64decode(response)
            buffer.write(content)
            responses = HttpResponse(
                buffer.getvalue(),
                content_type="application/pdf",
            )
            responses["Content-Disposition"] = f"inline;filename={filenameFromApp}"
            return responses
        except Exception as e:
            messages.error(request, e)
            print(e)
            return redirect("TrainingDetail", pk=pk)


class Disciplinary(UserObjectMixins, View):
    async def get(self, request):
        try:
            empNo = await sync_to_async(request.session.__getitem__)("Employee_No_")
            full_Name = await sync_to_async(request.session.__getitem__)("full_name")
            ctx = {}
            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")
            async with aiohttp.ClientSession() as session:
                task_get_advances = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session,
                        "/QyEmployeeDisciplinaryHeaders",
                        "EmployeeNo",
                        "eq",
                        empNo,
                    )
                )
                response = await asyncio.gather(task_get_advances)
                openCase = [x for x in response[0] if x["Senttoemployee"] == True]
                ctx = {
                    "res": openCase,
                    "full": full_Name,
                    "encoded_string": encoded_string,
                    "image_format": image_format,
                }
        except Exception as e:
            logging.exception(e)
            return redirect("dashboard")
        return render(request, "disciplinary.html", ctx)


class DisciplineDetail(View, UserObjectMixins):
    async def get(self, request, pk):
        try:
            ctx = {}
            full_Name = await sync_to_async(request.session.__getitem__)("full_name")
            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")
            async with aiohttp.ClientSession() as session:
                task_get_dis = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session,
                        "/QyEmployeeDisciplinaryHeaders",
                        "DisciplinaryNos",
                        "eq",
                        pk,
                    )
                )
                task_get_lines = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session,
                        "/QyEmployeeDisciplinaryLines",
                        "RefferenceNo",
                        "eq",
                        pk,
                    )
                )
                task_get_attachments = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyDocumentAttachments", "No_", "eq", pk
                    )
                )
                response = await asyncio.gather(
                    task_get_dis, task_get_lines, task_get_attachments
                )
                openLines = [x for x in response[1]]

                allFiles = [x for x in response[2]]

                ctx = {
                    "res": response[0][0],
                    "full": full_Name,
                    "line": openLines,
                    "file": allFiles,
                    "encoded_string": encoded_string,
                    "image_format": image_format,
                }

        except Exception as e:
            logging.exception(e)
            return redirect("dashboard")
        return render(request, "disciplineDetail.html", ctx)


class DisciplinaryResponse(UserObjectMixins, View):
    async def post(self, request, pk):
        try:
            soap_headers = await sync_to_async(request.session.__getitem__)(
                "soap_headers"
            )
            empNo = request.session.__getitem__("Employee_No_")
            myUserId = request.session.__getitem__("User_ID")
            caseNo = request.POST.get("caseNo")
            response = request.POST.get("response")

            response = self.make_soap_request(
                soap_headers,
                "FnEmployeeDisciplinaryCaseResponse",
                pk,
                empNo,
                caseNo,
                response,
                myUserId,
            )
            if response == True:
                messages.success(request, "updated successfully")
                return redirect("DisciplineDetail", pk=pk)
            messages.error(request, f"{response}")
            return redirect("DisciplineDetail", pk=pk)
        except Exception as e:
            logging.exception(e)
            return redirect("DisciplineDetail", pk=pk)


class UploadDisciplinaryAttachment(UserObjectMixins, View):
    def post(self, request, pk):
        try:
            attachments = request.FILES.getlist("attachment")
            soap_headers = request.session["soap_headers"]
            tableID = 52177486
            attachment_names = []
            response = False

            for file in attachments:
                fileName = file.name
                attachment_names.append(fileName)
                attachment = base64.b64encode(file.read())

                response = self.upload_attachment(
                    soap_headers,
                    pk,
                    fileName,
                    attachment,
                    tableID,
                    request.session["User_ID"],
                )
            if response is not None:
                if response == True:
                    messages.success(
                        request,
                        "Uploaded {} attachments successfully".format(len(attachments)),
                    )
                    return redirect("DisciplineDetail", pk=pk)
                messages.error(request, "Upload failed: {}".format(response))
                return redirect("DisciplineDetail", pk=pk)
            messages.error(request, "Upload failed: Response from server was None")
            return redirect("DisciplineDetail", pk=pk)
        except Exception as e:
            messages.error(request, "Upload failed: {}".format(e))
            logging.exception(e)
            return redirect("DisciplineDetail", pk=pk)


class FnGetOldSystemPayslip(UserObjectMixins, View):
    def post(self, request):
        try:
            soap_headers = request.session["soap_headers"]
            employeeNo = request.session["Employee_No_"]
            monthYear = request.POST.get("monthYear")

            month, year = map(int, monthYear.split("/"))

            filenameFromApp = f"Payslip_For_{month}_{year}.pdf"

            response = self.make_soap_request(
                soap_headers, "FnGetOldSystemPayslip", employeeNo, int(month), int(year)
            )

            content = base64.b64decode(response)
            response = HttpResponse(content, content_type="application/pdf")
            response["Content-Disposition"] = f"attachment;filename={filenameFromApp}"
            return response
        except KeyError as e:
            messages.info(request, "Session Expired. Please Login")
            return redirect("auth")
        except Exception as e:
            messages.error(request, f"{e}")
            logging.exception(e)
            return redirect("PayrollDocuments")


class FnGetOldSystemP9(UserObjectMixins, View):
    def post(self, request):
        try:
            soap_headers = request.session["soap_headers"]
            employeeNo = request.session["Employee_No_"]
            Year = int(request.POST.get("Year"))

            filenameFromApp = f"P9_For_{Year}.pdf"

            response = self.make_soap_request(
                soap_headers, "FnGetOldSystemP9", employeeNo, Year
            )

            content = base64.b64decode(response)
            response = HttpResponse(content, content_type="application/pdf")
            response["Content-Disposition"] = f"attachment;filename={filenameFromApp}"
            return response
        except KeyError as e:
            messages.info(request, "Session Expired. Please Login")
            return redirect("auth")
        except Exception as e:
            messages.error(request, f"{e}")
            logging.exception(e)
            return redirect("PayrollDocuments")


class get_director(UserObjectMixins, View):
    def get(self, request):
        try:
            HOD_User = request.session["HOD_User"]

            return JsonResponse(HOD_User, safe=False)

        except Exception as e:
            logging.exception(e)
            return JsonResponse({"error": str(e)}, safe=False)

class OfficialTrips(UserObjectMixins, View):
    async def get(self, request):
        try:
            UserId = await sync_to_async(request.session.__getitem__)("User_ID")
            async with aiohttp.ClientSession() as session:
                task_get_trip = asyncio.ensure_future(
                    self.fetch_one_filtered_data(
                        session, "/QyOfficialTrips", "UserID", "eq", UserId
                    )
                )

                response = await asyncio.gather(task_get_trip)
                # print(response[0]["data"])
                openTrips = [x for x in response[0]["data"] if x["Status"] == "Open"]
                pendingTrips = [x for x in response[0]["data"] if x["Status"] == "Pending"]
                approvedTrips = [x for x in response[0]["data"] if x["Status"] == "Approved"]
                ctx = {
                    "openTrips": openTrips,
                    "pendingTrips": pendingTrips,
                    "approvedTrips": approvedTrips,
                }
                return render(request, "officialTrips.html", ctx)
        except Exception as e:
            print(e)
            messages.error(request, f"{e}")
            return redirect("dashboard")
    
    async def post(self, request):
        try:
            soap_headers = await sync_to_async(request.session.__getitem__)("soap_headers")
            UserId = await sync_to_async(request.session.__getitem__)("User_ID")
            Employee_No_ = await sync_to_async(request.session.__getitem__)("Employee_No_")
            myAction = request.POST.get("myAction")
            applicationNo = request.POST.get("applicationNo")
            startDate = datetime.strptime(request.POST.get("startDate"), "%Y-%m-%d").date()
            endDate = datetime.strptime(request.POST.get("endDate"), "%Y-%m-%d").date()
            # noOfDays = float(request.POST.get("noOfDays"))
            purpose = request.POST.get("purpose")
            print(startDate, endDate, Employee_No_, myAction)
            response = self.make_soap_request(soap_headers, "FnOfficialTrips", applicationNo, startDate, Employee_No_, startDate, endDate, purpose, endDate, UserId, myAction)
            print('response:', response)
            return redirect("OfficialTripsDetail", pk=response)
        except Exception as e:
            print(e)
            messages.error(request, f"{e}")
            return redirect("OfficialTrips")
        
class OfficialTripsDetail(UserObjectMixins, View):
    async def get(self, request, pk):
        try:
            UserId = await sync_to_async(request.session.__getitem__)("User_ID")
            async with aiohttp.ClientSession() as session:
                task_get_trip = asyncio.ensure_future(
                    self.fetch_one_filtered_data(
                        session, "/QyOfficialTrips", "ApplicationNo", "eq", pk
                    )
                )
                task_get_trip_approvers = asyncio.ensure_future(
                    self.fetch_one_filtered_data(
                        session, "/QyApprovalEntries", "Document_No_", "eq", pk
                    )
                )
                task_get_trip_attachments = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyDocumentAttachments", "No_", "eq", pk
                    )
                )

                response = await asyncio.gather(task_get_trip, task_get_trip_approvers, task_get_trip_attachments)
                ctx = {
                    "res": response[0]["data"][0],
                    "Approvers": response[1],
                    "file": response[2]
                }
                return render(request, "officialTripsDetail.html", ctx)
        except Exception as e:
            print(e)
            messages.error(request, f"{e}")
            return redirect("OfficialTrips")

class officialTripAttachments(UserObjectMixins, View):
    async def post(self, request, pk):
        try:
            print("Trip attachments")
            soap_headers = await sync_to_async(request.session.__getitem__)("soap_headers")
            UserId = await sync_to_async(request.session.__getitem__)("User_ID")
            attachments = request.FILES.getlist("attachment")
            tableID = 50138
            attachment_names = []
            response = False
            for file in attachments:
                fileName = file.name
                attachment_names.append(fileName)
                attachment = base64.b64encode(file.read())
                print("file response start")
                response = self.make_soap_request(
                    soap_headers,
                    "FnUploadAttachedDocument",
                    pk,
                    fileName,
                    attachment,
                    tableID,
                    UserId
                )
                print("file response")
            if response is not None:
                if response == True:
                    message = "Uploaded {} attachments successfully".format(len(attachments))
                    messages.success(request, message)
                    return redirect("OfficialTripsDetail", pk=pk)
                
                messages.error(request, response)
                return redirect("OfficialTripsDetail", pk=pk)
            messages.error(request, "Upload failed: Response from server was None")
            return redirect("OfficialTripsDetail", pk=pk)
        except Exception as e:
            messages.error(request, e)
            # logging.exception(e)
            return redirect("OfficialTripsDetail", pk=pk)
        
class officialTripApproval(UserObjectMixins, View):
    async def post(self, request, pk):
        try:
            print("Trip Approval")
            soap_headers = await sync_to_async(request.session.__getitem__)("soap_headers")
            Employee_No_ = await sync_to_async(request.session.__getitem__)("Employee_No_")
            print(Employee_No_, pk)
            response = self.make_soap_request(
                soap_headers,
                "FnRequestOfficialTripsApproval",
                Employee_No_,
                pk
            )
            print(response)
            return redirect("OfficialTripsDetail", pk=pk)
        except Exception as e:
            print(e)
            messages.error(request, e)
            return redirect("OfficialTripsDetail", pk=pk)



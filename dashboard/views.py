import logging
from django.http import JsonResponse
from django.shortcuts import render, redirect
import datetime
from datetime import datetime, timedelta
from django.contrib import messages
from django.views import View
from myRequest.views import UserObjectMixins
from asgiref.sync import sync_to_async
import aiohttp
import asyncio
from django.core.cache import cache

# Create your views here.


class Dashboard(UserObjectMixins, View):
    async def get(self, request):
        try:
            User_ID = await sync_to_async(request.session.__getitem__)("User_ID")
            Employee_No_ = await sync_to_async(request.session.__getitem__)(
                "Employee_No_"
            )
            HOD_User = await sync_to_async(request.session.__getitem__)("HOD_User")
            full_name = await sync_to_async(request.session.__getitem__)("full_name")
            empAppraisal = ""
            pending_approval_count = 0
            total_leave = 0
            ctx = {}

            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")

            async with aiohttp.ClientSession() as session:
                task_get_leave = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyLeaveApplications", "User_ID", "eq", User_ID
                    )
                )
                task_get_training = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session,
                        "/QyTrainingRequests",
                        "Employee_No",
                        "eq",
                        Employee_No_,
                    )
                )

                task_get_surrender = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyImprestSurrenders", "User_Id", "eq", User_ID
                    )
                )
                task_get_claim = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyStaffClaims", "User_Id", "eq", User_ID
                    )
                )
                task_get_purchase = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session,
                        "/QyPurchaseRequisitionHeaders",
                        "Employee_No_",
                        "eq",
                        Employee_No_,
                    )
                )
                task_get_repair = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session,
                        "/QyRepairRequisitionHeaders",
                        "Requested_By",
                        "eq",
                        User_ID,
                    )
                )
                task_get_store = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session,
                        "/QyStoreRequisitionHeaders",
                        "Requested_By",
                        "eq",
                        User_ID,
                    )
                )

                task_get_general = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session,
                        "/QyGeneralRequisitionHeaders",
                        "Requested_By",
                        "eq",
                        User_ID,
                    )
                )

                task_get_approvals = asyncio.ensure_future(
                    self.simple_double_filtered_data(
                        session,
                        "/QyApprovalEntries",
                        "Approver_ID",
                        "eq",
                        User_ID,
                        "and",
                        "Status",
                        "eq",
                        "Open",
                    )
                )

                # task_get_approvals = asyncio.ensure_future(
                #     self.simple_one_filtered_data(
                #         session,
                #         "/QyApprovalEntries",
                #         "Approver_ID",
                #         "eq",
                #         User_ID,
                #     )
                # )

                response = await asyncio.gather(
                    task_get_leave,
                    task_get_training,
                    task_get_surrender,
                    task_get_claim,
                    task_get_purchase,
                    task_get_repair,
                    task_get_store,
                    task_get_general,
                    task_get_approvals,
                )

                total_leave = len(response[0])  # type: ignore
                open_leave = sum(1 for leave in response[0] if leave["Status"] == "Open")  # type: ignore
                app_leave_list = sum([1 for leave in response[0] if leave["Status"] == "Released"])  # type: ignore
                pending_leave = sum([1 for leave in response[0] if leave["Status"] == "Pending Approval"])  # type: ignore

                total_training = len(response[1])  # type: ignore
                open_training = sum(1 for training in response[1] if training["Status"] == "Open")  # type: ignore
                app_train_list = sum([1 for training in response[1] if training["Status"] == "Released"])  # type: ignore
                pendTrain = sum([1 for training in response[1] if training["Status"] == "Pending Approval"])  # type: ignore

                total_surrender = len(response[2])  # type: ignore
                open_surrender = sum(1 for surrender in response[2] if surrender["Status"] == "Open")  # type: ignore
                app_surrender_list = sum([1 for surrender in response[2] if surrender["Status"] == "Released"])  # type: ignore
                pending_surrender = sum([1 for surrender in response[2] if surrender["Status"] == "Pending Approval"])  # type: ignore

                total_claims = len(response[3])  # type: ignore
                open_claim = sum(1 for claim in response[3] if claim["Status"] == "Open")  # type: ignore
                app_claim_list = sum([1 for claim in response[3] if claim["Status"] == "Released"])  # type: ignore
                pending_claims = sum([1 for claim in response[3] if claim["Status"] == "Pending Approval"])  # type: ignore

                total_purchase = len(response[4])  # type: ignore
                open_purchase = sum(1 for purchase in response[4] if purchase["Status"] == "Open")  # type: ignore
                app_purchase_list = sum([1 for purchase in response[4] if purchase["Status"] == "Released"])  # type: ignore
                pending_purchase = sum([1 for purchase in response[4] if purchase["Status"] == "Pending Approval"])  # type: ignore

                total_repair = len(response[5])  # type: ignore
                open_repair = sum(1 for repair in response[5] if repair["Status"] == "Open")  # type: ignore
                app_repair_list = sum([1 for repair in response[5] if repair["Status"] == "Released"])  # type: ignore
                pending_repair = sum([1 for repair in response[5] if repair["Status"] == "Pending Approval"])  # type: ignore

                total_store = len(response[6])  # type: ignore
                open_store = sum(1 for store in response[6] if store["Status"] == "Open")  # type: ignore
                app_store_list = sum([1 for store in response[6] if store["Status"] == "Released"])  # type: ignore
                pending_store = sum([1 for store in response[6] if store["Status"] == "Pending Approval"])  # type: ignore

                open_general = sum(1 for general in response[7] if general["Status"] == "Open")  # type: ignore
                pending_general = sum([1 for general in response[7] if general["Status"] == "Pending Approval"])  # type: ignore
                approved_general = sum([1 for general in response[7] if general["Status"] == "Released"])  # type: ignore
                
                # open_approvals = [x for x in response[8] if x["Status"] == "Open"]
                pending_approval_count = len(response[8])

            ctx = {
                "total_leave": total_leave,
                "open_leave": open_leave,
                "app_leave_list": app_leave_list,
                "pending_leave": pending_leave,
                "total_training": total_training,
                "open_training": open_training,
                "app_train_list": app_train_list,
                "pendTrain": pendTrain,
                "total_surrender": total_surrender,
                "open_surrender": open_surrender,
                "app_surrender_list": app_surrender_list,
                "pending_surrender": pending_surrender,
                "total_claims": total_claims,
                "open_claim": open_claim,
                "app_claim_list": app_claim_list,
                "pending_claims": pending_claims,
                "total_purchase": total_purchase,
                "open_purchase": open_purchase,
                "app_purchase_list": app_purchase_list,
                "pending_purchase": pending_purchase,
                "total_repair": total_repair,
                "open_repair": open_repair,
                "app_repair_list": app_repair_list,
                "pending_repair": pending_repair,
                "total_store": total_store,
                "open_store": open_store,
                "app_store_list": app_store_list,
                "pending_store": pending_store,
                "empAppraisal": empAppraisal,
                # "pending_approval_count": pending_approval_count,
                "today": self.todays_date,
                "full": full_name,
                "HOD_User": HOD_User,
                "open_general": open_general,
                "pending_general": pending_general,
                "approved_general": approved_general,
                "pending_approval_count": pending_approval_count,
                "encoded_string": encoded_string,
                "image_format": image_format,
            }
        except (
            aiohttp.ClientError,
            aiohttp.ServerDisconnectedError,
            aiohttp.ClientResponseError,
        ) as e:
            print(e)
            messages.error(request, "Connection Error")
            return redirect("auth")
        except Exception as e:
            print(e)
            messages.error(request, "Connection/network error,retry")
            return redirect("auth")

        return render(request, "main/dashboard.html", ctx)


class Leave_Notification(UserObjectMixins, View):
    async def get(self, request):
        try:
            tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
            notification = []
            async with aiohttp.ClientSession() as session:
                task_leavers = asyncio.ensure_future(
                    self.simple_double_filtered_data(
                        session,
                        "/QyLeaveApplications",
                        "Leave_Period",
                        "eq",
                        "PER 2021",
                        "and",
                        "Status",
                        "eq",
                        "Released",
                    )
                )
                response = await asyncio.gather(task_leavers)
                notification = [x for x in response[0] if x["Start_Date"] == tomorrow]
                return JsonResponse({"notification": notification})

        except Exception as e:
            logging.exception(e)
            return redirect("dashboard")


class LeaveBalance(UserObjectMixins, View):
    async def post(self, request):
        try:
            leave_type = request.POST.get("leave_type")
            soap_headers = await sync_to_async(request.session.__getitem__)(
                "soap_headers"
            )
            Employee_No_ = await sync_to_async(request.session.__getitem__)(
                "Employee_No_"
            )
            Leave_Period = "2023- CON"
            Employment_Type = await sync_to_async(request.session.__getitem__)(
                "Employment_Type"
            )

            async with aiohttp.ClientSession() as session:
                task = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session,
                        "/QyLeavePeriods",
                        "Employment_Type",
                        "eq",
                        Employment_Type,
                    )
                )
                responses = await asyncio.gather(task)

                for period in responses[0]:
                    if period["Current"] == True:
                        Leave_Period = period["Leave_Period"]

                response = self.make_soap_request(
                    soap_headers,
                    "FnGetEmployeeLeaveBalance",
                    Employee_No_,
                    leave_type,
                    Leave_Period,
                )
                print("balance", response)
                return JsonResponse(response, safe=False)
        except Exception as e:
            logging.exception(e)
            return JsonResponse(str(e), safe=False)


class Feedback(UserObjectMixins, View):
    async def post(self, request):
        try:
            message = request.POST.get("message")
            soap_headers = await sync_to_async(request.session.__getitem__)(
                "soap_headers"
            )

            response = self.make_soap_request(
                soap_headers, "FnEmployeeMessage", message
            )
            if response == True:
                return JsonResponse({"response": True}, safe=False)
            return JsonResponse({"response": False}, safe=False)
        except Exception as e:
            logging.exception(e)
            return JsonResponse(str(e), safe=False)


class Manual(View):
    def get(self, request):
        try:
            userId = request.session["User_ID"]
            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")
        except KeyError as e:
            print(e)
            messages.success(request, "Session Expired. Please Login")
            return redirect("auth")
        ctx = {
            "full": userId,
            "encoded_string": encoded_string,
            "image_format": image_format,
        }
        return render(request, "manual.html", ctx)

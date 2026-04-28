from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.views import View
from myRequest.views import UserObjectMixins
import aiohttp
import asyncio
from django.contrib import messages
from asgiref.sync import sync_to_async
import logging
from django.core.cache import cache
from datetime import datetime


class SessionTimeoutMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.session.get_expiry_age() <= 0:
            return redirect("auth")
        return self.get_response(request)


class Acting(View, UserObjectMixins):
    async def get(self, request):
        try:
            ctx = {}
            empNo = await sync_to_async(request.session.__getitem__)("Employee_No_")
            full_Name = await sync_to_async(request.session.__getitem__)("full_name")
            User_Responsibility_Center = await sync_to_async(
                request.session.__getitem__
            )("User_Responsibility_Center")
            Region = await sync_to_async(request.session.__getitem__)("Region")

            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")
            async with aiohttp.ClientSession() as session:
                task_get_advances = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session,
                        "/QyEmployeeActingPositions",
                        "Employee_No_",
                        "eq",
                        empNo,
                    )
                )
                task_get_company_jobs = asyncio.ensure_future(
                    self.simple_fetch_data(session, "/QyCompanyJobs")
                )

                get_relieved_emp = asyncio.ensure_future(
                    self.simple_double_filtered_data(
                        session,
                        "/QyEmployees",
                        "Global_Dimension_1_Code",
                        "eq",
                        Region,
                        "and",
                        "Global_Dimension_2_Code",
                        "eq",
                        User_Responsibility_Center[0],
                    )
                )

                response = await asyncio.gather(
                    task_get_advances, task_get_company_jobs, get_relieved_emp
                )

                new_acting = [x for x in response[0] if x["Status"] == "New"]
                pending_promotions = [
                    x for x in response[0] if x["Status"] == "Pending Approval"
                ]
                released = [x for x in response[0] if x["Status"] == "Approved"]
                company_jobs = [x for x in response[1]]
                relieved_employees = [x for x in response[2] if x["No_"] != empNo]
            ctx = {
                "new_acting": new_acting,
                "pending_promotions": pending_promotions,
                "released": released,
                "full": full_Name,
                "company_jobs": company_jobs,
                "encoded_string": encoded_string,
                "image_format": image_format,
                "relieved_employees": relieved_employees,
            }
        except Exception as e:
            print(e)
            logging.exception(e)
            return redirect("dashboard")
        return render(request, "acting.html", ctx)

    async def post(self, request):
        try:
            actingPosition = request.POST.get("actingPosition")
            soap_headers = await sync_to_async(request.session.__getitem__)(
                "soap_headers"
            )
            empNo = await sync_to_async(request.session.__getitem__)("Employee_No_")
            User_ID = await sync_to_async(request.session.__getitem__)("User_ID")
            docNo = request.POST.get("docNo")
            relievedEmployee = request.POST.get("relievedEmployee")
            startDate = datetime.strptime(
                request.POST.get("startDate"), "%Y-%m-%d"
            ).date()
            endDate = datetime.strptime(request.POST.get("endDate"), "%Y-%m-%d").date()
            actingReason = request.POST.get("actingReason")
            myAction = request.POST.get("myAction")

            response = self.make_soap_request(
                soap_headers,
                "FnEmployeeActingRequest",
                docNo,
                empNo,
                actingPosition,
                relievedEmployee,
                startDate,
                endDate,
                actingReason,
                User_ID,
                myAction,
            )
            if response != "" and response != None and response != "0":
                messages.success(request, f"{response} added successfully")
                return redirect("ActingDetails", pk=response)
            messages.error(request, f"{response}")
            return redirect("acting")
        except Exception as e:
            logging.exception(e)
            messages.error(request, f"{e}")
            return redirect("acting")


class ActingDetails(View, UserObjectMixins):
    async def get(self, request, pk):
        try:
            ctx = {}
            full_Name = await sync_to_async(request.session.__getitem__)("full_name")
            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")
            async with aiohttp.ClientSession() as session:
                task_get_advances = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyEmployeeActingPositions", "No", "eq", pk
                    )
                )
                task_get_approvers = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyApprovalEntries", "Document_No_", "eq", pk
                    )
                )
                response = await asyncio.gather(task_get_advances, task_get_approvers)
                Approvers = [x for x in response[1]]
                advances = [x for x in response[0]]

                ctx = {
                    "res": advances[0],
                    "full": full_Name,
                    "Approvers": Approvers,
                    "encoded_string": encoded_string,
                    "image_format": image_format,
                }

        except Exception as e:
            logging.exception(e)
            return redirect("acting")
        return render(request, "acting_details.html", ctx)


class submitActing(View, UserObjectMixins):
    async def post(self, request):
        try:
            soap_headers = await sync_to_async(request.session.__getitem__)(
                "soap_headers"
            )
            empNo = request.session.__getitem__("Employee_No_")
            docNo = request.POST.get("docNo")
            myAction = request.POST.get("myAction")

            response = self.make_soap_request(
                soap_headers, "FnEmployeeActingApproval", docNo, empNo, myAction
            )
            if response:
                messages.success(request, "updated successfully")
                return redirect("ActingDetails", pk=docNo)
            messages.error(request, f"{response}")
            return redirect("promotions")
        except Exception as e:
            logging.exception(e)
            return redirect("ActingDetails", pk=docNo)

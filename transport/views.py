import base64
from django.shortcuts import render, redirect
from django.views import View
from myRequest.views import UserObjectMixins
import aiohttp
import asyncio
from django.contrib import messages
from asgiref.sync import sync_to_async
import logging
from django.core.cache import cache
from django.http import HttpResponse, JsonResponse
import io as BytesIO
from datetime import datetime


# Create your views here.
class Transport(UserObjectMixins, View):
    async def get(self, request):
        empNo = await sync_to_async(request.session.__getitem__)("Employee_No_")
        full_Name = await sync_to_async(request.session.__getitem__)("full_name")
        encoded_string = cache.get("encoded_string")
        image_format = cache.get("image_format")
        ctx = {}
        async with aiohttp.ClientSession() as session:
            task_get_transport = asyncio.ensure_future(
                self.simple_one_filtered_data(
                    session,
                    "/QyTransportRequisitions",
                    "Employee_No_",
                    "eq",
                    empNo,
                )
            )
            response = await asyncio.gather(task_get_transport)

            open_transport = [x for x in response[0] if x["Status"] == "Open"]
            pending_transport = [
                x for x in response[0] if x["Status"] == "Pending Approval"
            ]
            released = [x for x in response[0] if x["Status"] == "Approved"]

            ctx = {
                "open_transport": open_transport,
                "pending_transport": pending_transport,
                "released": released,
                "full": full_Name,
                "encoded_string": encoded_string,
                "image_format": image_format,
            }
        return render(request, "transport.html", ctx)

    async def post(self, request):
        try:
            soap_headers = await sync_to_async(request.session.__getitem__)(
                "soap_headers"
            )
            reqNo = request.POST.get("reqNo")
            empNo = await sync_to_async(request.session.__getitem__)("Employee_No_")
            travelingReason = request.POST.get("travelingReason")
            transportMode = int(request.POST.get("transportMode"))
            destination = request.POST.get("destination")
            startDate = datetime.strptime(
                request.POST.get("startDate"), "%Y-%m-%d"
            ).date()
            startTime = datetime.strptime(request.POST.get("startTime"), "%H:%M").time()
            endDate = datetime.strptime(request.POST.get("endDate"), "%Y-%m-%d").date()
            endTime = datetime.strptime(request.POST.get("endTime"), "%H:%M").time()
            useEmployeeVehicle = eval(request.POST.get("useEmployeeVehicle"))
            carCapacity = request.POST.get("carCapacity")
            calculateAllowance = eval(request.POST.get("calculateAllowance"))
            User_ID = await sync_to_async(request.session.__getitem__)("User_ID")
            myAction = request.POST.get("myAction")
            response = self.make_soap_request(
                soap_headers,
                "FnTransportRequestHeader",
                reqNo,
                empNo,
                travelingReason,
                transportMode,
                destination,
                startDate,
                startTime,
                endDate,
                endTime,
                useEmployeeVehicle,
                carCapacity,
                calculateAllowance,
                User_ID,
                myAction,
            )
            if response != "" and response != None and response != "0":
                messages.success(request, "Saved successfully")
                return redirect("TransportDetails", pk=response)
            messages.error(request, f"{response}")
            return redirect("Transport")

        except Exception as e:
            logging.exception(e)
            messages.error(request, f"{e}")
            return redirect("Transport")


class TransportDetails(View, UserObjectMixins):
    async def get(self, request, pk):
        try:
            ctx = {}
            full_Name = await sync_to_async(request.session.__getitem__)("full_name")
            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")

            async with aiohttp.ClientSession() as session:
                task = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyTransportRequisitions", "Request_No_", "eq", pk
                    )
                )
                task_get_approvers = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyApprovalEntries", "Document_No_", "eq", pk
                    )
                )
                task_get_lines = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session,
                        "/QyTransportRequisitionEmployees",
                        "Request_No_",
                        "eq",
                        pk,
                    )
                )

                task_get_employees = asyncio.ensure_future(
                    self.simple_fetch_data(session, "/QyEmployees")
                )

                response = await asyncio.gather(
                    task,
                    task_get_approvers,
                    task_get_lines,
                    task_get_employees,
                )

                header = [x for x in response[0]]
                Approvers = [x for x in response[1]]
                lines = [x for x in response[2]]

                employees = [x for x in response[3]]
                ctx = {
                    "res": header[0],
                    "full": full_Name,
                    "Approvers": Approvers,
                    "encoded_string": encoded_string,
                    "image_format": image_format,
                    "lines": lines,
                    "employees": employees,
                }

        except Exception as e:
            logging.exception(e)
            return redirect("BudgetMemo")
        return render(request, "transport_details.html", ctx)

    async def post(self, request, pk):
        try:
            soap_headers = await sync_to_async(request.session.__getitem__)(
                "soap_headers"
            )
            employeeNo = request.POST.get("employeeNo")
            usersId = await sync_to_async(request.session.__getitem__)("User_ID")
            myAction = request.POST.get("myAction")

            response = self.make_soap_request(
                soap_headers,
                "FnTransportTravellingEmployees",
                pk,
                employeeNo,
                usersId,
                myAction,
            )
            if response == True:
                messages.success(request, "Saved Successfully")
                return redirect("TransportDetails", pk=pk)
            messages.error(request, f"{response}")
            return redirect("TransportDetails", pk=pk)
        except Exception as e:
            logging.exception(e)
            messages.error(request, f"{e}")
            return redirect("TransportDetails", pk=pk)


class SubmitTransport(View, UserObjectMixins):
    def post(self, request, pk):
        try:
            soap_headers = request.session["soap_headers"]
            Employee_No_ = request.session["Employee_No_"]
            myAction = request.POST.get("myAction")

            response = self.make_soap_request(
                soap_headers, "FnTransportRequestApproval", pk, Employee_No_, myAction
            )
            if response == True:
                messages.success(request, "Request sent successfully")
                return redirect("TransportDetails", pk=pk)
            messages.error(request, f"{response}")
            return redirect("TransportDetails", pk=pk)
        except Exception as e:
            logging.exception(e)
            return redirect("TransportDetails", pk=pk)

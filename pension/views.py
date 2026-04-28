from django.shortcuts import render, redirect
from django.contrib import messages
from django.views import View
from myRequest.views import UserObjectMixins
import asyncio
import aiohttp
from datetime import datetime
from asgiref.sync import sync_to_async
import logging
from django.core.cache import cache


# Create your views here.
class Pension(UserObjectMixins, View):
    async def get(self, request):
        try:
            employee_no = await sync_to_async(request.session.__getitem__)(
                "Employee_No_"
            )
            fullname = await sync_to_async(request.session.__getitem__)("full_name")
            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")

            async with aiohttp.ClientSession() as session:
                task_get_beneficiaries = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session,
                        "/QyEmployeeBeneficiaries",
                        "EmployeeNo",
                        "eq",
                        employee_no,
                    )
                )
                task_get_pension = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyPensionPayments", "Principal", "eq", employee_no
                    )
                )

                task_relationship = asyncio.ensure_future(
                    self.simple_fetch_data(session, "/QyRelationshipsSetup")
                )

                response = await asyncio.gather(
                    task_get_beneficiaries, task_get_pension, task_relationship
                )

                new_beneficiaries = [x for x in response[0]]
                new_pension = [x for x in response[1]]
                relationship = [x for x in response[2]]

                ctx = {
                    "new_beneficiaries": new_beneficiaries,
                    "new_pension": new_pension,
                    "full": fullname,
                    "encoded_string": encoded_string,
                    "image_format": image_format,
                    "relationship": relationship,
                }
        except KeyError as e:
            messages.error(request, e)
            return redirect("auth")

        return render(request, "pension.html", ctx)

    async def post(self, request):
        try:
            soap_headers = await sync_to_async(request.session.__getitem__)(
                "soap_headers"
            )
            employeeBeneficiaryNo = request.POST.get("BeneficiaryNo")
            empNo = await sync_to_async(request.session.__getitem__)("Employee_No_")
            User_ID = await sync_to_async(request.session.__getitem__)("User_ID")
            relationship = request.POST.get("relationship")
            myAction = request.POST.get("myAction")
            firstName = request.POST.get("firstName")
            middleName = request.POST.get("middleName")
            lastName = request.POST.get("lastName")
            dateOfBirth = datetime.strptime(
                request.POST.get("dateOfBirth"), "%Y-%m-%d"
            ).date()
            gender = int(request.POST.get("gender"))
            phone = request.POST.get("phone")
            percentage = float(request.POST.get("percentage"))

            response = self.make_soap_request(
                soap_headers,
                "FnEmployeeBeneficiary",
                employeeBeneficiaryNo,
                empNo,
                relationship,
                firstName,
                middleName,
                lastName,
                dateOfBirth,
                gender,
                phone,
                percentage,
                User_ID,
                myAction,
            )
            if response != "" and response != None and response != "0":
                messages.success(request, "added successfully")
                return redirect("pension")
            messages.error(request, f"{response}")
            return redirect("pension")

        except Exception as e:
            logging.exception(e)
            messages.error(request, f"{e}")
            return redirect("pension")

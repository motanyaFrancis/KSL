 var deleteBtn = $('<button>').addClass('btn btn-danger').attr({
     'data-toggle': 'tooltip',
     'data-placement': 'top',
     'title': 'Delete'
 }).html('<i class="fas fa-trash-alt"></i>');

 var deleteForm = $('<form>').attr('method', 'post').css('display',
     'inline-block');
 deleteForm.append($('<input>').attr({
     'type': 'hidden',
     'name': 'needNo',
     'value': needNo
 }));
 deleteForm.append(deleteBtn);

 row.append($('<td>').append(deleteForm));
 deleteBtn.click(function (e) {
     e.preventDefault();
     $.ajax({
         url: "/RemoveTrainingLine/" + pk + "/",
         type: 'POST',
         dataType: 'json',
         data: {
             needNo: needNo,
             csrfmiddlewaretoken: $(
                 'input[name=csrfmiddlewaretoken]').val()
         },
         success: function (data) {
             if (data['success'] == true) {
                 iziToast.show({
                     theme: 'dark',
                     backgroundColor: '#239B56',
                     icon: 'las la-check-circle',
                     title: 'Yeah',
                     message: data['message'],
                     position: 'topRight',
                     progressBarColor: '#F4F6F7',
                 });
                 Training_Lines_Data(pk);
             } else {
                 iziToast.show({
                     theme: 'dark',
                     icon: 'las la-exclamation',
                     title: 'Error',
                     message: data['error'],
                     position: 'topRight',
                     progressBarColor: '#ff0800',
                 });
             }
         },
         error: function (xhr, status, error) {
             console.log('Error:', error);
         }
     });
 });